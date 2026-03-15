"""
2D/3D Accelerator Hardware Abstraction Layer (HAL)

This module provides a platform-agnostic interface for hardware-accelerated
2D and 3D operations. Abstracts RGA (RK), VPC (Qualcomm), NPP (NVIDIA), etc.

Example Usage:
    from openpilot.system.hardware import HARDWARE

    accel = HARDWARE.get_accelerator_hal()

    # Resize frame
    resized = accel.resize(frame, dst_width=1920, dst_height=1080)

    # Format conversion
    nv12 = accel.convert_format(frame, src_fmt='RGB', dst_fmt='NV12')

    # Crop and resize
    roi = accel.crop_resize(frame, x=100, y=100, w=640, h=480,
                            dst_w=320, dst_h=240)
"""

from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
import numpy as np

from openpilot.common.hardware.hal.base import HALInterface


class AcceleratorType(Enum):
  """Types of hardware accelerators."""
  RGA = auto()         # Rockchip Raster Graphic Acceleration
  VPC = auto()         # Qualcomm Video Processing Core
  NPP = auto()         # NVIDIA Performance Primitives
  VPI = auto()         # NVIDIA Vision Programming Interface
  MPP = auto()         # Media Process Platform (Rockchip)
  OPENCL = auto()      # OpenCL GPU acceleration
  VULKAN = auto()      # Vulkan compute


class InterpolationType(Enum):
  """Image interpolation methods."""
  NEAREST = auto()     # Nearest neighbor (fastest, lowest quality)
  LINEAR = auto()      # Bilinear interpolation
  CUBIC = auto()       # Bicubic interpolation (best quality)
  LANCZOS = auto()     # Lanczos resampling
  AREA = auto()        # Area resampling (good for downscaling)


class RotationAngle(Enum):
  """Rotation angles."""
  ROTATE_0 = 0
  ROTATE_90 = 90
  ROTATE_180 = 180
  ROTATE_270 = 270


@dataclass
class AcceleratorCapabilities:
  """Accelerator hardware capabilities.

  Attributes:
    accelerator_type: Type of accelerator
    max_resolution: Maximum supported resolution
    supports_rotation: Supports rotation operations
    supports_scaling: Supports resize/scale operations
    supports_format_conversion: Supports pixel format conversion
    supports_letterbox: Supports letterboxing/padding
    supports_crop: Supports cropping
    supported_formats: List of supported pixel formats
  """
  accelerator_type: AcceleratorType
  max_resolution: tuple[int, int]
  supports_rotation: bool
  supports_scaling: bool
  supports_format_conversion: bool
  supports_letterbox: bool
  supports_crop: bool
  supported_formats: list[str]


@dataclass
class ResizeConfig:
  """Resize operation configuration.

  Attributes:
    dst_width: Target width
    dst_height: Target height
    interpolation: Interpolation method
    maintain_aspect: Maintain aspect ratio (add letterbox if needed)
    dst_format: Output pixel format (None=same as input)
  """
  dst_width: int
  dst_height: int
  interpolation: InterpolationType = InterpolationType.LINEAR
  maintain_aspect: bool = False
  dst_format: str | None = None


@dataclass
class CropConfig:
  """Crop operation configuration.

  Attributes:
    x: X coordinate of top-left corner
    y: Y coordinate of top-left corner
    width: Crop width
    height: Crop height
  """
  x: int
  y: int
  width: int
  height: int


@dataclass
class TransformResult:
  """Result of transform operation.

  Attributes:
    data: Output image data
    width: Output width
    height: Output height
    format: Output pixel format
    processing_time_us: Processing time in microseconds
  """
  data: np.ndarray
  width: int
  height: int
  format: str
  processing_time_us: int


class AcceleratorInterface(HALInterface):
  """Hardware-agnostic 2D/3D accelerator interface.

  This abstract class defines the contract for hardware-accelerated
  image and video processing operations.

  Performance Notes:
    - All operations are asynchronous where possible
    - Data transfers to/from accelerator should be minimized
    - Batch operations when possible

  Memory Management:
    - Input/output data may be copied to accelerator memory
    - Some implementations support zero-copy with specific memory types
  """

  @abstractmethod
  def get_capabilities(self) -> AcceleratorCapabilities:
    """Get accelerator capabilities.

    Returns:
      AcceleratorCapabilities describing hardware features
    """

  @abstractmethod
  def resize(
    self,
    src: np.ndarray,
    config: ResizeConfig
  ) -> TransformResult:
    """Resize image using hardware acceleration.

    Args:
      src: Source image (numpy array)
      config: Resize configuration

    Returns:
      TransformResult with resized image

    Raises:
      RuntimeError: If resize fails
      ValueError: If input format not supported
    """

  @abstractmethod
  def crop(
    self,
    src: np.ndarray,
    config: CropConfig
  ) -> TransformResult:
    """Crop image region.

    Args:
      src: Source image
      config: Crop configuration

    Returns:
      TransformResult with cropped image
    """

  @abstractmethod
  def crop_resize(
    self,
    src: np.ndarray,
    crop_config: CropConfig,
    resize_config: ResizeConfig
  ) -> TransformResult:
    """Crop then resize in one operation (more efficient).

    Args:
      src: Source image
      crop_config: Crop configuration
      resize_config: Resize configuration

    Returns:
      TransformResult with cropped and resized image
    """

  @abstractmethod
  def convert_format(
    self,
    src: np.ndarray,
    src_format: str,
    dst_format: str
  ) -> TransformResult:
    """Convert pixel format.

    Args:
      src: Source image
      src_format: Source format ('NV12', 'RGB', etc.)
      dst_format: Destination format

    Returns:
      TransformResult with converted image
    """

  @abstractmethod
  def rotate(
    self,
    src: np.ndarray,
    angle: RotationAngle
  ) -> TransformResult:
    """Rotate image.

    Args:
      src: Source image
      angle: Rotation angle

    Returns:
      TransformResult with rotated image
    """

  @abstractmethod
  def letterbox(
    self,
    src: np.ndarray,
    dst_width: int,
    dst_height: int,
    fill_value: int = 0
  ) -> TransformResult:
    """Add letterbox padding to maintain aspect ratio.

    Args:
      src: Source image
      dst_width: Target width
      dst_height: Target height
      fill_value: Padding value (0-255)

    Returns:
      TransformResult with letterboxed image
    """

  @abstractmethod
  def normalize(
    self,
    src: np.ndarray,
    mean: tuple[float, float, float],
    std: tuple[float, float, float]
  ) -> TransformResult:
    """Normalize image for neural network input.

    Args:
      src: Source image
      mean: Mean values for each channel
      std: Standard deviation values

    Returns:
      TransformResult with normalized image (float32)
    """

  @abstractmethod
  def batch_resize(
    self,
    srcs: list[np.ndarray],
    config: ResizeConfig
  ) -> list[TransformResult]:
    """Resize multiple images efficiently.

    Args:
      srcs: List of source images
      config: Resize configuration

    Returns:
      List of TransformResults
    """

  def initialize(self) -> None:
    """Initialize accelerator subsystem."""
    self._initialized = True

  def shutdown(self) -> None:
    """Shutdown accelerator subsystem."""
    self._initialized = False


__all__ = [
  # Enums
  'AcceleratorType',
  'InterpolationType',
  'RotationAngle',

  # Dataclasses
  'AcceleratorCapabilities',
  'ResizeConfig',
  'CropConfig',
  'TransformResult',

  # Classes
  'AcceleratorInterface',
]
