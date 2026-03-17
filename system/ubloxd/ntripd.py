#!/usr/bin/env python3
"""NTRIP Client Daemon for RK3576 ZED-F9P-04B RTK corrections.

Connects to an NTRIP caster, receives RTCM3.3 differential correction
data, and feeds it to the ZED-F9P-04B via UART2 (/dev/ttyS2) to achieve
RTK Fixed centimeter-level positioning.

NTRIP protocol (RTCM 104 NTRIP v1/v2):
  → TCP socket to caster:port
  → HTTP-like GET /mountpoint HTTP/1.0
  ← ICY 200 OK\r\n\r\n  (then raw RTCM3.3 binary stream)
  → NMEA GGA sent every GGA_INTERVAL seconds (VRS/NEAR position feedback)

Params (set via eop_panel GPS/RTK section):
  EOPRTKEnabled   — master RTK switch (RK3576 only)
  EOPNTRIPEnabled — enable this daemon's correction injection
  EOPNTRIPCaster  — NTRIP caster hostname or IP
  EOPNTRIPPort    — caster TCP port (default 2101)
  EOPNTRIPMount   — mountpoint name (e.g. NEAREST, MSM4)

Hardware:
  /dev/ttyS2 — ZED-F9P-04B RTCM3.3 injection port (UART2 on RK3576-B V12)
"""
from __future__ import annotations

import base64
import select
import signal
import socket
import sys
import time
from datetime import datetime, UTC

import serial

from cereal import messaging
from openpilot.common.params import Params
from openpilot.common.realtime import Ratekeeper
from openpilot.common.swaglog import cloudlog

# RTCM injection port — ZED-F9P UART2 on RK3576
RTCM_PORT = "/dev/ttyS2"
RTCM_BAUD = 115200

# Intervals
GGA_INTERVAL = 5.0    # seconds between GGA position reports to caster
RECONNECT_MIN = 2.0   # minimum backoff before reconnect
RECONNECT_MAX = 30.0  # maximum backoff cap

# User-Agent header sent to NTRIP caster
NTRIP_AGENT = "NTRIP EOP10/1.0 (openpilot-fork)"


# ============================================================================
# GGA Builder
# ============================================================================

def _nmea_checksum(sentence: str) -> str:
  """XOR checksum of sentence body (between $ and *)."""
  ck = 0
  for ch in sentence:
    ck ^= ord(ch)
  return f"{ck:02X}"


def build_gga(lat: float, lon: float, alt: float,
              num_sv: int = 8, hdop: float = 1.0) -> str:
  """Build an NMEA GGA sentence from current GPS position.

  Used to feed position back to VRS/NEAR NTRIP networks that need the
  rover location to generate custom correction streams.
  """
  t = datetime.now(UTC)
  ts = t.strftime("%H%M%S.00")

  lat_deg = int(abs(lat))
  lat_min = (abs(lat) - lat_deg) * 60.0
  ns = 'N' if lat >= 0 else 'S'

  lon_deg = int(abs(lon))
  lon_min = (abs(lon) - lon_deg) * 60.0
  ew = 'E' if lon >= 0 else 'W'

  body = (
    f"GPGGA,{ts},"
    f"{lat_deg:02d}{lat_min:07.4f},{ns},"
    f"{lon_deg:03d}{lon_min:07.4f},{ew},"
    f"1,{num_sv:02d},{hdop:.1f},{alt:.1f},M,0.0,M,,"
  )
  return f"${body}*{_nmea_checksum(body)}\r\n"


# ============================================================================
# NTRIP Client
# ============================================================================

class NTRIPClient:
  """Low-level NTRIP v1 TCP client.

  Handles the HTTP-like handshake, ICY 200 response, and raw RTCM
  data streaming.  Sends periodic GGA reports for VRS/NEAR networks.
  """

  RECV_SIZE = 4096
  HEADER_TIMEOUT = 5.0   # seconds to wait for ICY 200 header

  def __init__(self, caster: str, port: int, mountpoint: str,
               user: str = "", password: str = ""):
    self.caster = caster
    self.port = port
    self.mountpoint = mountpoint.lstrip('/')
    self.user = user
    self.password = password
    self._sock: socket.socket | None = None

  def connect(self) -> None:
    """Open TCP connection and complete NTRIP handshake."""
    self._sock = socket.create_connection((self.caster, self.port), timeout=10.0)
    self._sock.setblocking(False)

    # Build request
    req = (
      f"GET /{self.mountpoint} HTTP/1.0\r\n"
      f"Host: {self.caster}\r\n"
      f"User-Agent: {NTRIP_AGENT}\r\n"
      f"Accept: */*\r\n"
      f"Connection: close\r\n"
    )
    if self.user or self.password:
      creds = base64.b64encode(f"{self.user}:{self.password}".encode()).decode()
      req += f"Authorization: Basic {creds}\r\n"
    req += "\r\n"

    self._sock.setblocking(True)
    self._sock.sendall(req.encode())
    self._sock.setblocking(False)

    # Read until ICY 200 OK or error header
    header = b""
    deadline = time.monotonic() + self.HEADER_TIMEOUT
    while b"\r\n\r\n" not in header:
      if time.monotonic() > deadline:
        raise TimeoutError("NTRIP: no ICY header within timeout")
      rlist, _, _ = select.select([self._sock], [], [], 0.5)
      if rlist:
        header += self._sock.recv(256)

    first_line = header.split(b"\r\n")[0].decode(errors='ignore')
    if "200" not in first_line and "ICY" not in first_line:
      raise ConnectionError(f"NTRIP: unexpected response: {first_line}")

  def send_gga(self, gga: str) -> None:
    """Send NMEA GGA position report to caster (VRS/NEAR support)."""
    if self._sock is None:
      return
    try:
      self._sock.setblocking(True)
      self._sock.sendall(gga.encode())
      self._sock.setblocking(False)
    except OSError:
      pass

  def recv_rtcm(self, timeout: float = 0.1) -> bytes | None:
    """Non-blocking receive of RTCM data from caster.

    Returns:
      bytes  — RTCM data received (len > 0)
      b""    — timeout, nothing received (not an error)
      None   — socket closed or error (trigger reconnect)
    """
    if self._sock is None:
      return b""
    rlist, _, _ = select.select([self._sock], [], [], timeout)
    if not rlist:
      return b""
    try:
      data = self._sock.recv(self.RECV_SIZE)
      return data if data else None   # empty recv = peer closed gracefully
    except OSError:
      return None                     # socket error = disconnected

  def close(self) -> None:
    if self._sock is not None:
      try:
        self._sock.close()
      except OSError:
        pass
      self._sock = None


# ============================================================================
# RTCM Writer — ZED-F9P UART2
# ============================================================================

class RTCMWriter:
  """Injects RTCM3.3 bytes into ZED-F9P UART2."""

  def __init__(self, port: str = RTCM_PORT, baud: int = RTCM_BAUD):
    self._port = port
    self._baud = baud
    self._serial: serial.Serial | None = None

  def open(self) -> None:
    self._serial = serial.Serial(self._port, self._baud, timeout=0.1)

  def write(self, data: bytes) -> bool:
    if self._serial is None or not self._serial.is_open:
      return False
    try:
      self._serial.write(data)
      return True
    except serial.SerialException:
      return False

  def close(self) -> None:
    if self._serial is not None:
      self._serial.close()
      self._serial = None


# ============================================================================
# NTRIPd Daemon
# ============================================================================

class NTRIPd:
  """NTRIP client daemon — feeds RTCM corrections to ZED-F9P UART2.

  Lifecycle:
    - Polls params every loop for config changes (no restart needed)
    - Connects when EOPNTRIPEnabled=1 and caster/mountpoint are set
    - Reconnects on disconnect with capped exponential backoff
    - Publishes injection stats to cloudlog
  """

  def __init__(self):
    self.params = Params()
    self.sm = messaging.SubMaster(['gpsLocationExternal'])
    self._client: NTRIPClient | None = None
    self._writer: RTCMWriter | None = None
    self._running = False
    self._lat = 0.0
    self._lon = 0.0
    self._alt = 0.0
    self._has_fix = False
    self._backoff = RECONNECT_MIN
    self._last_gga = 0.0
    self._bytes_injected = 0

  def _read_config(self) -> tuple[bool, str, int, str]:
    """Read NTRIP config from params. Returns (enabled, caster, port, mount)."""
    enabled = (self.params.get_bool("EOPRTKEnabled") and
               self.params.get_bool("EOPNTRIPEnabled"))
    caster = self.params.get("EOPNTRIPCaster") or ""
    try:
      port = int(self.params.get("EOPNTRIPPort") or "2101")
    except ValueError:
      port = 2101
    mount = self.params.get("EOPNTRIPMount") or ""
    return enabled, caster.strip(), port, mount.strip()

  def _update_position(self) -> None:
    """Update lat/lon/alt from gpsLocationExternal if available."""
    self.sm.update(0)
    if self.sm.updated['gpsLocationExternal']:
      gps = self.sm['gpsLocationExternal']
      if gps.flags & 1:  # valid bit
        self._lat = gps.latitude
        self._lon = gps.longitude
        self._alt = gps.altitude
        self._has_fix = True

  def _connect(self, caster: str, port: int, mount: str) -> bool:
    """Attempt to connect to NTRIP caster. Returns True on success."""
    self._disconnect()
    try:
      client = NTRIPClient(caster, port, mount)
      client.connect()
      self._client = client
      cloudlog.info(f"NTRIPd: connected to {caster}:{port}/{mount}")

      # Open RTCM writer
      writer = RTCMWriter()
      writer.open()
      self._writer = writer

      self._backoff = RECONNECT_MIN
      return True
    except Exception as e:
      cloudlog.warning(f"NTRIPd: connect failed ({caster}:{port}/{mount}): {e}")
      return False

  def _disconnect(self) -> None:
    if self._client is not None:
      self._client.close()
      self._client = None
    if self._writer is not None:
      self._writer.close()
      self._writer = None

  def run(self) -> None:
    self._running = True
    rk = Ratekeeper(10, print_delay_threshold=None)  # 10 Hz main loop

    connected_caster = ""
    connected_mount = ""
    next_reconnect = 0.0

    while self._running:
      self._update_position()

      enabled, caster, port, mount = self._read_config()

      # Disconnect if disabled or config changed
      if self._client is not None:
        if not enabled or caster != connected_caster or mount != connected_mount:
          cloudlog.info("NTRIPd: config changed or disabled, disconnecting")
          self._disconnect()
          connected_caster = ""
          connected_mount = ""

      # Connect if enabled and not yet connected
      if enabled and caster and mount and self._client is None:
        if time.monotonic() >= next_reconnect:
          if self._connect(caster, port, mount):
            connected_caster = caster
            connected_mount = mount
          else:
            self._backoff = min(self._backoff * 2, RECONNECT_MAX)
            next_reconnect = time.monotonic() + self._backoff
            cloudlog.info(f"NTRIPd: retrying in {self._backoff:.0f}s")

      # Data relay loop
      if self._client is not None:
        # Send GGA position update to caster (VRS/NEAR)
        now = time.monotonic()
        if now - self._last_gga >= GGA_INTERVAL:
          if self._has_fix:
            gga = build_gga(self._lat, self._lon, self._alt)
          else:
            gga = build_gga(0.0, 0.0, 0.0)  # placeholder until fix acquired
          self._client.send_gga(gga)
          self._last_gga = now

        # Receive RTCM and inject to ZED-F9P UART2
        rtcm = self._client.recv_rtcm()
        if rtcm:                   # bytes with data → inject
          if self._writer and self._writer.write(rtcm):
            self._bytes_injected += len(rtcm)
        elif rtcm is None:         # None → peer closed / socket error
          cloudlog.warning("NTRIPd: caster disconnected")
          self._disconnect()
          self._backoff = RECONNECT_MIN
          next_reconnect = time.monotonic() + self._backoff
        # b"" (select timeout, no data) → do nothing

      rk.monitor_time()

  def stop(self) -> None:
    self._running = False
    self._disconnect()


def main() -> None:
  daemon = NTRIPd()

  def _handler(sig, frame):
    daemon.stop()
    sys.exit(0)

  signal.signal(signal.SIGINT, _handler)
  signal.signal(signal.SIGTERM, _handler)
  daemon.run()


if __name__ == "__main__":
  main()
