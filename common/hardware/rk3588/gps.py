"""RK3588 GPS HAL — u-blox NEO-M8U-06B (UART7) + RTCM feed (UART2).

The RK3588 base platform (LubanCat-5 BTB) uses the u-blox NEO-M8U-06B,
an Untethered Dead Reckoning (UDR) GNSS module with an integrated 3-axis
IMU (accelerometer + gyroscope). The IMU enables continued positioning
when GNSS signals are temporarily lost (tunnels, parking structures).

NEO-M8U-06B key specs:
  - Constellations: GPS L1 C/A, GLONASS, Galileo E1B/C, BeiDou B1, SBAS, QZSS
  - Standard accuracy: 2.5 m CEP (GNSS), improved with sensor fusion (UDR)
  - Dead reckoning: continues position via IMU when GNSS lost
  - Update rate: up to 30 Hz (standard nav), 10 Hz recommended
  - Serial baud default: 9600 (factory); typically 115200 after configuration
  - Protocol: NMEA 0183 + UBX (u-blox proprietary)
  - NOT RTK capable (see rk3576/gps.py for ZED-F9P-04B RTK)

NMEA GGA quality codes from NEO-M8U:
  1 = GNSS fix (standard)
  2 = DGPS / SBAS augmented
  6 = Dead Reckoning (IMU-only, no GNSS signal)

Hardware: EnhancedOpenPilot RK3588 (LubanCat-5 BTB)
  UART7 (/dev/ttyS7) — NEO-M8U-06B NMEA + UBX port
  UART2 (/dev/ttyS2) — RTCM feed (optional, unused on base platform)

Usage (HAL style):
  from openpilot.system.hardware import HARDWARE
  gps = HARDWARE.get_gps_hal()
  gps.configure(GPSConfig(update_rate_hz=10))
  data = gps.read()

Usage (Legacy style - still works):
  from openpilot.common.hardware.rk3588.gps import GPSReader
  gps = GPSReader()
  gps.open()
  nmea = gps.read_nmea()
"""

from __future__ import annotations

import serial
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Iterator, Callable

from openpilot.common.hardware.hal.gps import (
  GPSInterface, GPSConfig, GPSData, GPSTime, GPSInfo,
  GPSFixType, GPSSystem
)


# ============================================================================
# GPS Configuration
# ============================================================================

@dataclass(frozen=True)
class GPSUartConfig:
  """GPS UART hardware configuration for RK3588.

  NEO-M8U-06B ships at 9600 baud (factory default).
  EOP10 configures it to 115200 via UBX-CFG-PRT on first boot.
  """
  gps_port: str = "/dev/ttyS7"  # UART7 - NEO-M8U-06B NMEA/UBX port
  rtk_port: str = "/dev/ttyS2"  # UART2 - optional RTCM feed (unused on RK3588)
  gps_baud: int = 115200        # configured baud (factory default is 9600)
  rtk_baud: int = 115200
  timeout: float = 1.0


def is_gps_available(config: GPSUartConfig | None = None) -> bool:
  """Check if GPS hardware is present."""
  cfg = config or GPSUartConfig()
  return Path(cfg.gps_port).exists()


def is_rtk_available(config: GPSUartConfig | None = None) -> bool:
  """Check if RTK correction port is present."""
  cfg = config or GPSUartConfig()
  return Path(cfg.rtk_port).exists()


# ============================================================================
# RK3588 GPS HAL Implementation
# ============================================================================

class GPSReader(GPSInterface):
  """RK3588 GPS HAL - Direct UART implementation following lubancat pattern.

  This class IS the HAL implementation - no wrapper layer.
  Inherits from GPSInterface for cross-platform compatibility.
  """

  def __init__(self, hardware=None):
    """Initialize GPS HAL.

    Args:
      hardware: RK3588Hardware instance (optional, for HAL compatibility)
    """
    super().__init__(hardware)
    self._uart_cfg = GPSUartConfig()
    self._gps_serial: serial.Serial | None = None
    self._rtk_serial: serial.Serial | None = None
    self._callback: Callable[[GPSData], None] | None = None
    self._reader_thread: threading.Thread | None = None
    self._running = False
    self._lock = threading.RLock()
    # Accumulated NMEA state — updated piecemeal across GGA/RMC/GSA/GSV sentences
    self._gps_state = GPSData()

  # ========================================================================
  # HAL Interface Methods
  # ========================================================================

  def initialize(self) -> None:
    """Initialize GPS subsystem (HAL requirement)."""
    if not is_gps_available():
      raise RuntimeError("GPS hardware not available")
    self._gps_serial = serial.Serial(
      self._uart_cfg.gps_port,
      self._uart_cfg.gps_baud,
      timeout=self._uart_cfg.timeout
    )
    self._rtk_serial = serial.Serial(
      self._uart_cfg.rtk_port,
      self._uart_cfg.rtk_baud,
      timeout=self._uart_cfg.timeout
    )
    self._initialized = True

  def shutdown(self) -> None:
    """Shutdown GPS subsystem (HAL requirement)."""
    with self._lock:
      self._running = False
      if self._reader_thread is not None:
        self._reader_thread.join(timeout=1.0)
        self._reader_thread = None
      self.close()
      self._initialized = False

  def configure(self, config: GPSConfig) -> None:
    """Configure GPS parameters (HAL method)."""
    self._ensure_initialized()
    # TODO: Send UBX configuration commands

  def read(self) -> GPSData:
    """Read current GPS data (HAL method)."""
    self._ensure_initialized()

    with self._lock:
      if self._gps_serial is None or not self._gps_serial.is_open:
        return GPSData(valid=False)

      try:
        line = self._gps_serial.readline().decode('ascii', errors='ignore')
        return self._parse_nmea(line)
      except Exception:
        return GPSData(valid=False)

  def read_time(self) -> GPSTime:
    """Read GPS time (HAL method)."""
    return GPSTime(valid=False)  # TODO: Parse from NMEA

  def set_data_callback(self, callback: Callable[[GPSData], None] | None) -> None:
    """Set callback for GPS data updates (HAL method)."""
    self._ensure_initialized()

    with self._lock:
      self._callback = callback

      if callback is not None and not self._running:
        self._running = True
        self._reader_thread = threading.Thread(target=self._reader_loop, daemon=True)
        self._reader_thread.start()
      elif callback is None and self._running:
        self._running = False

  def get_info(self) -> GPSInfo:
    """Get GPS hardware information (HAL method)."""
    return GPSInfo(
      name="RK3588 GPS (u-blox NEO-M8U-06B, UART7)",
      supports_rtk=False,   # NEO-M8U-06B is not RTK capable
      max_update_rate=10,   # 10 Hz recommended; module supports up to 30 Hz
      supported_systems=[
        GPSSystem.GPS,
        GPSSystem.GLONASS,
        GPSSystem.GALILEO,
        GPSSystem.BEIDOU,
        GPSSystem.SBAS,
        GPSSystem.QZSS,
      ],
      has_internal_antenna=False,
      supports_external_antenna=True,
    )

  def reset(self, cold_start: bool = False) -> None:
    """Reset GPS receiver (HAL method)."""
    self._ensure_initialized()
    # TODO: Send UBX-CFG-RST command

  def set_baud(self, baud: int) -> None:
    """Set GPS serial baud rate."""
    self._ensure_initialized()
    with self._lock:
      if self._gps_serial:
        self._gps_serial.baudrate = baud

  def inject_correction(self, rtcm_data: bytes) -> bool:
    """Inject RTCM correction data for RTK (HAL method)."""
    self._ensure_initialized()

    with self._lock:
      if self._rtk_serial is None or not self._rtk_serial.is_open:
        return False

      try:
        self._rtk_serial.write(rtcm_data)
        return True
      except Exception:
        return False

  def get_raw_nmea(self) -> Iterator[str]:
    """Get raw NMEA sentence stream (HAL method)."""
    self._ensure_initialized()

    while True:
      if self._gps_serial is not None and self._gps_serial.is_open:
        try:
          line = self._gps_serial.readline().decode('ascii', errors='ignore')
          if line.startswith('$'):
            yield line.strip()
        except Exception:
          pass

  def get_raw_ubx(self) -> Iterator[bytes]:
    """Get raw UBX message stream (HAL method)."""
    return
    yield  # Empty generator

  # ========================================================================
  # LubanCat-Style Direct Methods (Legacy + Preferred)
  # ========================================================================

  def open(self) -> None:
    """Open GPS serial port (LubanCat pattern)."""
    if self._gps_serial is None:
      self._gps_serial = serial.Serial(
        self._uart_cfg.gps_port,
        self._uart_cfg.gps_baud,
        timeout=self._uart_cfg.timeout
      )

  def close(self) -> None:
    """Close GPS serial port (LubanCat pattern)."""
    if self._gps_serial is not None:
      self._gps_serial.close()
      self._gps_serial = None
    if self._rtk_serial is not None:
      self._rtk_serial.close()
      self._rtk_serial = None

  def read_nmea(self) -> str | None:
    """Read NMEA sentence (LubanCat pattern)."""
    if self._gps_serial is None:
      return None

    try:
      return self._gps_serial.readline().decode('ascii', errors='ignore').strip()
    except Exception:
      return None

  # ========================================================================
  # Internal Helpers
  # ========================================================================

  def _parse_nmea(self, nmea: str) -> GPSData:
    """Parse NMEA sentence, accumulating state across GGA/RMC/GSA/GSV.

    Sentence types handled:
      GGA — lat/lon, fix quality, altitude, HDOP, satellite count
      RMC — lat/lon, speed, heading, fix validity
      GSA — fix dimension (2D/3D), PDOP/VDOP
      GSV — total satellites visible
    """
    if not nmea.startswith('$'):
      return self._gps_state

    # Strip checksum before splitting
    sentence = nmea.split('*')[0]
    parts = sentence.split(',')
    if not parts:
      return self._gps_state

    talker = parts[0]  # e.g. '$GPGGA', '$GNGGA', '$GNRMC'

    try:
      if talker.endswith('GGA'):
        self._parse_gga(parts)
      elif talker.endswith('RMC'):
        self._parse_rmc(parts)
      elif talker.endswith('GSA'):
        self._parse_gsa(parts)
      elif talker.endswith('GSV'):
        self._parse_gsv(parts)
    except Exception:
      pass

    return self._gps_state

  def _parse_latlon(self, raw_lat: str, ns: str, raw_lon: str, ew: str) -> tuple[float, float] | None:
    """Parse NMEA lat/lon fields into signed decimal degrees."""
    if not raw_lat or not raw_lon:
      return None
    lat_deg = int(raw_lat[:2])
    lat_min = float(raw_lat[2:])
    lat = lat_deg + lat_min / 60.0
    if ns == 'S':
      lat = -lat

    lon_deg = int(raw_lon[:3])
    lon_min = float(raw_lon[3:])
    lon = lon_deg + lon_min / 60.0
    if ew == 'W':
      lon = -lon

    return lat, lon

  def _parse_gga(self, parts: list[str]) -> None:
    """Parse GGA — Fix data.

    fields: time, lat, N/S, lon, E/W, quality, numSV, HDOP, alt, M, geoid, M, age, stationID
    quality: 0=no fix, 1=GPS, 2=DGPS, 3=PPS, 4=RTK, 5=float RTK, 6=estimated
    """
    if len(parts) < 10:
      return

    quality = int(parts[6]) if parts[6] else 0
    if quality == 0:
      self._gps_state.valid = False
      self._gps_state.fix_type = GPSFixType.NO_FIX
      return

    latlon = self._parse_latlon(parts[2], parts[3], parts[4], parts[5])
    if latlon:
      self._gps_state.latitude, self._gps_state.longitude = latlon
      self._gps_state.valid = True

    # Altitude (field 9)
    if parts[9]:
      self._gps_state.altitude = float(parts[9])

    # HDOP → horizontal accuracy estimate (field 8)
    if parts[8]:
      self._gps_state.accuracy_horizontal = float(parts[8]) * 5.0  # rough HDOP→metres

    # Satellites used in fix (field 7)
    if parts[7]:
      self._gps_state.satellites = int(parts[7])

    # Fix type from quality indicator
    _quality_to_fix = {
      1: GPSFixType.FIX_3D,
      2: GPSFixType.FIX_3D,   # DGPS
      3: GPSFixType.FIX_3D,   # PPS
      4: GPSFixType.FIX_3D,   # RTK fixed
      5: GPSFixType.FIX_3D,   # float RTK
      6: GPSFixType.DEAD_RECKONING,
    }
    self._gps_state.fix_type = _quality_to_fix.get(quality, GPSFixType.FIX_3D)

  def _parse_rmc(self, parts: list[str]) -> None:
    """Parse RMC — Recommended Minimum Sentence.

    fields: time, status A/V, lat, N/S, lon, E/W, speed_knots, course_deg, date, mag_var, E/W
    """
    if len(parts) < 9:
      return

    status = parts[2]  # 'A' = valid, 'V' = void
    if status != 'A':
      self._gps_state.valid = False
      return

    latlon = self._parse_latlon(parts[3], parts[4], parts[5], parts[6])
    if latlon:
      self._gps_state.latitude, self._gps_state.longitude = latlon
      self._gps_state.valid = True

    # Speed: knots → m/s
    if parts[7]:
      self._gps_state.speed_ms = float(parts[7]) * 0.514444

    # Course over ground
    if parts[8]:
      self._gps_state.heading = float(parts[8])

  def _parse_gsa(self, parts: list[str]) -> None:
    """Parse GSA — DOP and Active Satellites.

    fields: mode, fix(1/2/3), 12×svid, PDOP, HDOP, VDOP
    fix: 1=no fix, 2=2D, 3=3D
    """
    if len(parts) < 18:
      return

    fix_dim = int(parts[2]) if parts[2] else 1
    if fix_dim == 1:
      self._gps_state.fix_type = GPSFixType.NO_FIX
    elif fix_dim == 2:
      self._gps_state.fix_type = GPSFixType.FIX_2D
    # else: keep existing (GGA is more authoritative for 3D quality)

    # VDOP (field 17) → vertical accuracy
    if parts[17]:
      self._gps_state.accuracy_vertical = float(parts[17]) * 5.0  # rough VDOP→metres

  def _parse_gsv(self, parts: list[str]) -> None:
    """Parse GSV — Satellites in View.

    fields: total_msgs, msg_num, total_svs, [svid, elev, azim, snr]×4
    Only process first message to get total satellite count.
    """
    if len(parts) < 4:
      return

    # Total satellites visible (field 3) — same across all GSV messages
    if parts[3]:
      self._gps_state.satellites_visible = int(parts[3])

  def _reader_loop(self) -> None:
    """Background thread for reading GPS data."""
    while self._running:
      try:
        data = self.read()
        if data.valid and self._callback is not None:
          self._callback(data)
      except Exception:
        pass
      time.sleep(0.01)

  def _ensure_initialized(self) -> None:
    """Ensure GPS is initialized."""
    if not self._initialized:
      self.initialize()


# ============================================================================
# RTK Writer (Legacy Support)
# ============================================================================

class RTKWriter:
  """RTK correction writer for UART2."""

  def __init__(self):
    self._uart_cfg = GPSUartConfig()
    self._serial: serial.Serial | None = None

  def open(self) -> None:
    """Open RTK serial port."""
    self._serial = serial.Serial(
      self._uart_cfg.rtk_port,
      self._uart_cfg.rtk_baud,
      timeout=self._uart_cfg.timeout
    )

  def close(self) -> None:
    """Close RTK serial port."""
    if self._serial is not None:
      self._serial.close()
      self._serial = None

  def write_rtcm(self, data: bytes) -> bool:
    """Write RTCM correction data."""
    if self._serial is None:
      return False

    try:
      self._serial.write(data)
      return True
    except Exception:
      return False


# ============================================================================
# Backward Compatibility Alias
# ============================================================================

RK3588GPS = GPSReader

__all__ = ['GPSReader', 'RTKWriter', 'RK3588GPS', 'GPSUartConfig',
           'is_gps_available', 'is_rtk_available']
