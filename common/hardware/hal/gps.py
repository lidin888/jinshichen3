"""
GPS/GNSS Hardware Abstraction Layer (HAL)

This module provides a platform-agnostic interface for GPS operations.
Abstracts NMEA, UBX, and other GPS protocols.

Example Usage:
    from openpilot.system.hardware import HARDWARE

    gps = HARDWARE.get_gps_hal()

    # Read GPS data
    data = gps.read()
    if data.valid:
        print(f"Position: {data.latitude}, {data.longitude}")
        print(f"Speed: {data.speed_ms} m/s")
"""

from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from collections.abc import Iterator, Callable
import time

from openpilot.common.hardware.hal.base import HALInterface


class GPSFixType(Enum):
  """GPS fix quality types."""
  NO_FIX = auto()          # No fix
  DEAD_RECKONING = auto()  # Dead reckoning only
  FIX_2D = auto()          # 2D fix
  FIX_3D = auto()          # 3D fix
  GNSS_DEAD_RECKONING = auto()  # GNSS + dead reckoning
  TIME_ONLY = auto()       # Time only fix


class GPSSystem(Enum):
  """Global Navigation Satellite Systems."""
  GPS = auto()      # USA NAVSTAR
  GLONASS = auto()  # Russia
  GALILEO = auto()  # Europe
  BEIDOU = auto()   # China
  QZSS = auto()     # Japan
  SBAS = auto()     # Satellite Based Augmentation
  IMES = auto()     # Indoor Messaging


@dataclass
class GPSConfig:
  """GPS configuration.

  Attributes:
    update_rate_hz: Position update rate
    systems: List of GNSS systems to use
    enable_rtk: Enable Real-Time Kinematic if available
    nmea_output: Enable NMEA sentence output
    ubx_output: Enable UBX protocol output
  """
  update_rate_hz: int = 10
  systems: list[GPSSystem] = None
  enable_rtk: bool = False
  nmea_output: bool = True
  ubx_output: bool = False

  def __post_init__(self):
    if self.systems is None:
      self.systems = [GPSSystem.GPS, GPSSystem.GLONASS, GPSSystem.GALILEO]


@dataclass
class GPSData:
  """GPS position data.

  Attributes:
    valid: Whether data is valid
    timestamp: Unix timestamp
    latitude: Latitude in degrees (-90 to 90)
    longitude: Longitude in degrees (-180 to 180)
    altitude: Altitude in meters above sea level
    speed_ms: Speed in meters per second
    heading: Heading in degrees (0-360)
    accuracy_horizontal: Horizontal accuracy in meters
    accuracy_vertical: Vertical accuracy in meters
    accuracy_speed: Speed accuracy in m/s
    fix_type: Type of GPS fix
    satellites: Number of satellites used
    satellites_visible: Number of satellites visible
    gnss_systems: List of systems contributing to fix
  """
  valid: bool = False
  timestamp: float = 0.0
  latitude: float = 0.0
  longitude: float = 0.0
  altitude: float = 0.0
  speed_ms: float = 0.0
  heading: float = 0.0
  accuracy_horizontal: float = 999.9
  accuracy_vertical: float = 999.9
  accuracy_speed: float = 99.9
  fix_type: GPSFixType = GPSFixType.NO_FIX
  satellites: int = 0
  satellites_visible: int = 0
  gnss_systems: list[GPSSystem] = None

  def __post_init__(self):
    if self.gnss_systems is None:
      self.gnss_systems = []


@dataclass
class GPSTime:
  """GPS time information.

  Attributes:
    valid: Whether time is valid
    timestamp: Unix timestamp
    utc_offset: UTC offset in seconds
    leap_seconds: Current leap seconds
    accuracy_ns: Time accuracy in nanoseconds
  """
  valid: bool = False
  timestamp: float = 0.0
  utc_offset: int = 0
  leap_seconds: int = 18
  accuracy_ns: int = 0


@dataclass
class GPSInfo:
  """GPS hardware information.

  Attributes:
    name: Device name
    supports_rtk: Supports RTK corrections
    max_update_rate: Maximum update rate in Hz
    supported_systems: Supported GNSS systems
    has_internal_antenna: Has built-in antenna
    supports_external_antenna: Supports external antenna
  """
  name: str = "Unknown"
  supports_rtk: bool = False
  max_update_rate: int = 10
  supported_systems: list[GPSSystem] = None
  has_internal_antenna: bool = True
  supports_external_antenna: bool = True

  def __post_init__(self):
    if self.supported_systems is None:
      self.supported_systems = [GPSSystem.GPS]


class GPSInterface(HALInterface):
  """Hardware-agnostic GPS interface.

  This abstract class defines the contract for GPS operations
  across all platforms. Supports polling and callback-based
  data retrieval.

  Thread Safety:
    All methods should be thread-safe. Implementations should
    handle concurrent access to GPS hardware.
  """

  @abstractmethod
  def configure(self, config: GPSConfig) -> None:
    """Configure GPS parameters.

    Args:
      config: GPS configuration

    Raises:
      RuntimeError: If configuration fails
    """

  @abstractmethod
  def read(self) -> GPSData:
    """Read current GPS data (non-blocking).

    Returns:
      GPSData with current position, or invalid if no fix
    """

  @abstractmethod
  def read_time(self) -> GPSTime:
    """Read GPS time (non-blocking).

    Returns:
      GPSTime with current time
    """

  @abstractmethod
  def set_data_callback(self, callback: Callable[[GPSData], None] | None) -> None:
    """Set callback for GPS data updates.

    Args:
      callback: Function to call with GPS data, or None to disable
    """

  @abstractmethod
  def get_info(self) -> GPSInfo:
    """Get GPS hardware information.

    Returns:
      GPSInfo describing hardware capabilities
    """

  @abstractmethod
  def reset(self, cold_start: bool = False) -> None:
    """Reset GPS receiver.

    Args:
      cold_start: If True, clear all stored data (slower fix)
    """

  @abstractmethod
  def set_baud(self, baud: int) -> None:
    """Set GPS serial baud rate.

    Args:
      baud: Serial baud rate (bps)
    """

  @abstractmethod
  def inject_correction(self, rtcm_data: bytes) -> bool:
    """Inject RTCM correction data for RTK.

    Args:
      rtcm_data: RTCM correction message bytes

    Returns:
      True if injection successful
    """

  @abstractmethod
  def get_raw_nmea(self) -> Iterator[str]:
    """Get raw NMEA sentence stream.

    Yields:
      NMEA sentences as strings
    """

  @abstractmethod
  def get_raw_ubx(self) -> Iterator[bytes]:
    """Get raw UBX message stream.

    Yields:
      UBX messages as bytes
    """

  def initialize(self) -> None:
    """Initialize GPS subsystem."""
    self._initialized = True

  def shutdown(self) -> None:
    """Shutdown GPS subsystem."""
    self._initialized = False

  def wait_for_fix(
    self,
    timeout_sec: float = 60.0,
    min_fix_type: GPSFixType = GPSFixType.FIX_3D
  ) -> bool:
    """Wait for GPS fix.

    Args:
      timeout_sec: Maximum time to wait
      min_fix_type: Minimum acceptable fix type

    Returns:
      True if fix obtained, False if timeout

    Note:
      This is a convenience method that blocks. For non-blocking
      operation, use read() in a loop or set_data_callback().
    """
    start = time.monotonic()
    while time.monotonic() - start < timeout_sec:
      data = self.read()
      if data.valid and data.fix_type.value >= min_fix_type.value:
        return True
      time.sleep(0.1)
    return False


__all__ = [
  # Enums
  'GPSFixType',
  'GPSSystem',

  # Dataclasses
  'GPSConfig',
  'GPSData',
  'GPSTime',
  'GPSInfo',

  # Classes
  'GPSInterface',
]
