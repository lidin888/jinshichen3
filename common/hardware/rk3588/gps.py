"""RK3588 GPS HAL Implementation — UART7 (GPS) + UART2 (RTK).

Direct HAL implementation following lubancat serial patterns.
GPSReader inherits from GPSInterface for cross-platform compatibility.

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

Hardware: EnhancedOpenPilot RK3588 (LubanCat-5 BTB with direct GPIO)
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
  """GPS UART hardware configuration for RK3588."""
  gps_port: str = "/dev/ttyS7"  # UART7 - GPS receiver
  rtk_port: str = "/dev/ttyS2"  # UART2 - RTK corrections
  gps_baud: int = 115200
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
      name="RK3588 GPS (UART7)",
      supports_rtk=True,
      max_update_rate=10,
      supported_systems=[GPSSystem.GPS, GPSSystem.GLONASS, GPSSystem.GALILEO],
      has_internal_antenna=True,
      supports_external_antenna=True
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
    """Parse NMEA sentence to GPSData."""
    data = GPSData()

    try:
      if nmea.startswith('$') and 'RMC' in nmea:
        parts = nmea.split(',')
        if len(parts) >= 10 and parts[2] == 'A':
          data.valid = True
          # Parse latitude
          lat_deg = int(parts[3][:2])
          lat_min = float(parts[3][2:])
          data.latitude = lat_deg + lat_min / 60.0
          if parts[4] == 'S':
            data.latitude = -data.latitude

          # Parse longitude
          lon_deg = int(parts[5][:3])
          lon_min = float(parts[5][3:])
          data.longitude = lon_deg + lon_min / 60.0
          if parts[6] == 'W':
            data.longitude = -data.longitude

          # Parse speed and heading
          data.speed_ms = float(parts[7]) * 0.514444
          data.heading = float(parts[8])
          data.fix_type = GPSFixType.FIX_3D
    except Exception:
      pass

    return data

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
