"""
Camera Hardware Abstraction Layer (HAL)

This module provides a platform-agnostic interface for camera operations.
Abstracts V4L2, MediaTek, and other camera subsystems.

Example Usage:
    from openpilot.system.hardware import HARDWARE

    camera = HARDWARE.get_camera_hal()

    config = CameraConfig(
        width=1920,
        height=1080,
        fps=30,
        format=PixelFormat.NV12
    )

    camera.open('/dev/video0', config)
    camera.start()

    while running:
        frame = camera.get_frame(timeout_ms=100)
        if frame:
            process_frame(frame.data)

    camera.stop()
    camera.close()
"""

from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from collections.abc import Callable
import numpy as np

from openpilot.common.hardware.hal.base import HALInterface


class PixelFormat(Enum):
  """Supported pixel formats."""
  NV12 = auto()        # YUV 4:2:0 semi-planar
  NV21 = auto()        # YUV 4:2:0 semi-planar (UV swapped)
  YUV420 = auto()      # YUV 4:2:0 planar
  YUYV = auto()        # YUV 4:2:2 interleaved
  UYVY = auto()        # YUV 4:2:2 interleaved
  RGB = auto()         # RGB 8:8:8
  BGR = auto()         # BGR 8:8:8
  RGBA = auto()        # RGBA 8:8:8:8
  BGRA = auto()        # BGRA 8:8:8:8
  GRAY = auto()        # Grayscale
  RAW8 = auto()        # Raw Bayer 8-bit
  RAW10 = auto()       # Raw Bayer 10-bit
  RAW12 = auto()       # Raw Bayer 12-bit


class CameraType(Enum):
  """Camera interface types."""
  MIPI_CSI = auto()    # MIPI-CSI2 interface
  USB = auto()         # USB Video Class
  V4L2 = auto()        # Generic V4L2
  GMSL = auto()        # Gigabit Multimedia Serial Link
  FPD_LINK = auto()    # Flat Panel Display Link


@dataclass
class CameraConfig:
  """Camera capture configuration.

  Attributes:
    width: Frame width in pixels
    height: Frame height in pixels
    fps: Target frames per second
    format: Pixel format
    camera_type: Camera interface type
    buffer_count: Number of internal buffers (platform-specific)
    exposure_us: Initial exposure time in microseconds (0=auto)
    gain_db: Initial gain in dB (0=auto)
  """
  width: int = 1920
  height: int = 1080
  fps: int = 30
  format: PixelFormat = PixelFormat.NV12
  camera_type: CameraType = CameraType.V4L2
  buffer_count: int = 4
  exposure_us: int = 0
  gain_db: float = 0.0


@dataclass
class Frame:
  """Camera frame data.

  Attributes:
    data: Raw frame data (bytes or numpy array)
    timestamp_ns: Capture timestamp in nanoseconds
    sequence: Frame sequence number
    width: Frame width
    height: Frame height
    format: Pixel format
    exposure_us: Actual exposure time
    gain_db: Actual gain
  """
  data: np.ndarray
  timestamp_ns: int
  sequence: int
  width: int
  height: int
  format: PixelFormat
  exposure_us: int = 0
  gain_db: float = 0.0

  @property
  def yuv(self) -> np.ndarray | None:
    """Get YUV representation if available."""
    if self.format in (PixelFormat.NV12, PixelFormat.NV21, PixelFormat.YUV420):
      return self.data
    return None

  @property
  def rgb(self) -> np.ndarray | None:
    """Get RGB representation if available."""
    if self.format == PixelFormat.RGB:
      return self.data
    # Could add conversion logic here
    return None


@dataclass
class CameraInfo:
  """Camera device information.

  Attributes:
    device_path: Device path (e.g., '/dev/video0')
    name: Human-readable name
    supports_mjpeg: Supports MJPEG compression
    supports_h264: Supports H.264 compression
    min_exposure_us: Minimum exposure time
    max_exposure_us: Maximum exposure time
    resolutions: List of supported resolutions
  """
  device_path: str
  name: str
  supports_mjpeg: bool = False
  supports_h264: bool = False
  min_exposure_us: int = 1
  max_exposure_us: int = 1000000
  resolutions: list[tuple[int, int]] = None

  def __post_init__(self):
    if self.resolutions is None:
      self.resolutions = []


class CameraHAL(HALInterface):
  """Hardware-agnostic camera interface.

  This abstract class defines the contract for camera operations
  across all platforms. Supports both blocking and callback-based
  frame retrieval.

  Thread Safety:
    All methods should be thread-safe. Implementations should
    handle concurrent access appropriately.

  Lifecycle:
    1. Create instance via HARDWARE.get_camera_hal()
    2. Call open() with device and config
    3. Call start() to begin capture
    4. Get frames via get_frame() or callback
    5. Call stop() to pause capture
    6. Call close() to release resources
  """

  @abstractmethod
  def enumerate_cameras(self) -> list[CameraInfo]:
    """Enumerate available camera devices.

    Returns:
      List of available camera devices
    """

  @abstractmethod
  def open(self, device: str, config: CameraConfig) -> None:
    """Open camera device with configuration.

    Args:
      device: Device path (e.g., '/dev/video0') or identifier
      config: Camera configuration

    Raises:
      FileNotFoundError: If device doesn't exist
      RuntimeError: If camera can't be configured as requested
      ValueError: If config is invalid
    """

  @abstractmethod
  def close(self) -> None:
    """Close camera device and release resources.

    Safe to call even if camera is not open.
    """

  @abstractmethod
  def start(self) -> None:
    """Start video capture.

    Raises:
      RuntimeError: If camera not open or already started
    """

  @abstractmethod
  def stop(self) -> None:
    """Stop video capture.

    Safe to call even if not started.
    """

  @abstractmethod
  def get_frame(self, timeout_ms: int = 100) -> Frame | None:
    """Get next captured frame (blocking).

    Args:
      timeout_ms: Maximum time to wait for frame

    Returns:
      Frame if available, None if timeout

    Raises:
      RuntimeError: If camera not started
    """

  @abstractmethod
  def set_frame_callback(self, callback: Callable[[Frame], None] | None) -> None:
    """Set callback for frame delivery.

    Args:
      callback: Function to call with each frame, or None to disable

    Note:
      Callback may be called from a different thread. Keep it short
      and non-blocking. Use queue for heavy processing.
    """

  @abstractmethod
  def set_exposure(self, exposure_us: int) -> None:
    """Set exposure time.

    Args:
      exposure_us: Exposure time in microseconds (0=auto)

    Raises:
      ValueError: If exposure out of range
    """

  @abstractmethod
  def set_gain(self, gain_db: float) -> None:
    """Set analog gain.

    Args:
      gain_db: Gain in dB (0=auto)

    Raises:
      ValueError: If gain out of range
    """

  @abstractmethod
  def set_auto_exposure(self, enable: bool) -> None:
    """Enable/disable automatic exposure.

    Args:
      enable: True for auto-exposure, False for manual
    """

  @abstractmethod
  def get_camera_info(self) -> CameraInfo | None:
    """Get information about currently open camera.

    Returns:
      CameraInfo if camera is open, None otherwise
    """

  @abstractmethod
  def is_open(self) -> bool:
    """Check if camera is currently open."""

  @abstractmethod
  def is_capturing(self) -> bool:
    """Check if camera is currently capturing."""

  def initialize(self) -> None:
    """Initialize camera subsystem."""
    self._initialized = True

  def shutdown(self) -> None:
    """Shutdown camera subsystem."""
    if self.is_open():
      self.close()
    self._initialized = False


__all__ = [
  # Enums
  'PixelFormat',
  'CameraType',

  # Dataclasses
  'CameraConfig',
  'Frame',
  'CameraInfo',

  # Classes
  'CameraHAL',
]
