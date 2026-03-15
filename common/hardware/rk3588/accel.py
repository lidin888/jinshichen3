"""RK3588 Accelerator HAL Implementation — RGA (Raster Graphic Acceleration).

Direct HAL implementation following lubancat patterns.
RK3588Accelerator inherits from AcceleratorInterface.

Usage (HAL style):
  from openpilot.system.hardware import HARDWARE
  accel = HARDWARE.get_accelerator_hal()
  result = accel.resize(frame, ResizeConfig(dst_width=640, dst_height=480))

Usage (Legacy style - still works):
  from openpilot.common.hardware.rk3588 import rga
  resized = rga.resize(image, 640, 480)
"""

from __future__ import annotations

import time
import numpy as np

from openpilot.common.hardware.hal.accelerator import (
  AcceleratorInterface, AcceleratorCapabilities, AcceleratorType,
  RotationAngle, ResizeConfig, CropConfig, TransformResult
)

# Try to import RGA, fallback to CPU if not available
try:
  from openpilot.common.hardware.rk3588 import rga
  RGA_AVAILABLE = True
except ImportError:
  RGA_AVAILABLE = False
  rga = None


# ============================================================================
# RK3588 Accelerator HAL Implementation
# ============================================================================

class RK3588Accelerator(AcceleratorInterface):
  """RK3588 Accelerator HAL - RGA implementation following lubancat pattern.

  This class IS the HAL implementation - no wrapper layer.
  Inherits from AcceleratorInterface for cross-platform compatibility.
  """

  CAPABILITIES = AcceleratorCapabilities(
    accelerator_type=AcceleratorType.RGA,
    max_resolution=(8192, 8192),
    supports_rotation=True,
    supports_scaling=True,
    supports_format_conversion=True,
    supports_letterbox=True,
    supports_crop=True,
    supported_formats=['NV12', 'NV21', 'RGB', 'BGR', 'RGBA', 'BGRA'],
  )

  def __init__(self, hardware=None):
    """Initialize Accelerator HAL.

    Args:
      hardware: RK3588Hardware instance (optional, for HAL compatibility)
    """
    super().__init__(hardware)

  # ========================================================================
  # HAL Interface Methods
  # ========================================================================

  def initialize(self) -> None:
    """Initialize accelerator subsystem (HAL requirement)."""
    # RGA is stateless
    self._initialized = True

  def shutdown(self) -> None:
    """Shutdown accelerator subsystem (HAL requirement)."""
    self._initialized = False

  def get_capabilities(self) -> AcceleratorCapabilities:
    """Get accelerator capabilities (HAL method)."""
    return self.CAPABILITIES

  def resize(self, src: np.ndarray, config: ResizeConfig) -> TransformResult:
    """Resize image using hardware acceleration (HAL method)."""
    self._ensure_initialized()

    start_time = time.monotonic()

    try:
      if RGA_AVAILABLE:
        dst = rga.resize(src, config.dst_width, config.dst_height)
      else:
        # CPU fallback
        import cv2
        dst = cv2.resize(src, (config.dst_width, config.dst_height))

      elapsed_us = int((time.monotonic() - start_time) * 1e6)

      return TransformResult(
        data=dst,
        width=config.dst_width,
        height=config.dst_height,
        format='RGB',
        processing_time_us=elapsed_us
      )
    except Exception as e:
      raise RuntimeError(f"Resize failed: {e}")

  def crop(self, src: np.ndarray, config: CropConfig) -> TransformResult:
    """Crop image region (HAL method)."""
    self._ensure_initialized()

    start_time = time.monotonic()

    dst = src[
      config.y:config.y + config.height,
      config.x:config.x + config.width
    ]

    elapsed_us = int((time.monotonic() - start_time) * 1e6)

    return TransformResult(
      data=dst,
      width=config.width,
      height=config.height,
      format='RGB',
      processing_time_us=elapsed_us
    )

  def crop_resize(self, src: np.ndarray, crop_config: CropConfig,
                 resize_config: ResizeConfig) -> TransformResult:
    """Crop then resize in one operation (HAL method)."""
    self._ensure_initialized()

    start_time = time.monotonic()

    try:
      if RGA_AVAILABLE:
        dst = rga.crop_resize(
          src,
          crop_config.x, crop_config.y,
          crop_config.width, crop_config.height,
          resize_config.dst_width, resize_config.dst_height
        )
      else:
        # CPU fallback: crop then resize
        cropped = self.crop(src, crop_config)
        return self.resize(cropped.data, resize_config)

      elapsed_us = int((time.monotonic() - start_time) * 1e6)

      return TransformResult(
        data=dst,
        width=resize_config.dst_width,
        height=resize_config.dst_height,
        format='RGB',
        processing_time_us=elapsed_us
      )
    except Exception:
      # Fall back to CPU
      cropped = self.crop(src, crop_config)
      return self.resize(cropped.data, resize_config)

  def convert_format(self, src: np.ndarray, src_format: str,
                    dst_format: str) -> TransformResult:
    """Convert pixel format (HAL method)."""
    self._ensure_initialized()

    start_time = time.monotonic()

    try:
      if RGA_AVAILABLE:
        dst = rga.convert_format(src, src_format, dst_format)
      else:
        # CPU fallback using OpenCV
        import cv2
        conversion_map = {
          ('BGR', 'RGB'): cv2.COLOR_BGR2RGB,
          ('RGB', 'BGR'): cv2.COLOR_RGB2BGR,
          ('BGR', 'GRAY'): cv2.COLOR_BGR2GRAY,
          ('RGB', 'GRAY'): cv2.COLOR_RGB2GRAY,
        }
        code = conversion_map.get((src_format, dst_format))
        dst = cv2.cvtColor(src, code) if code else src

      elapsed_us = int((time.monotonic() - start_time) * 1e6)

      return TransformResult(
        data=dst,
        width=src.shape[1] if len(src.shape) > 1 else 0,
        height=src.shape[0] if len(src.shape) > 0 else 0,
        format=dst_format,
        processing_time_us=elapsed_us
      )
    except Exception as e:
      raise RuntimeError(f"Format conversion failed: {e}")

  def rotate(self, src: np.ndarray, angle: RotationAngle) -> TransformResult:
    """Rotate image (HAL method)."""
    self._ensure_initialized()

    start_time = time.monotonic()

    import cv2

    if angle == RotationAngle.ROTATE_90:
      dst = cv2.rotate(src, cv2.ROTATE_90_CLOCKWISE)
    elif angle == RotationAngle.ROTATE_180:
      dst = cv2.rotate(src, cv2.ROTATE_180)
    elif angle == RotationAngle.ROTATE_270:
      dst = cv2.rotate(src, cv2.ROTATE_90_COUNTERCLOCKWISE)
    else:
      dst = src

    elapsed_us = int((time.monotonic() - start_time) * 1e6)

    return TransformResult(
      data=dst,
      width=dst.shape[1] if len(dst.shape) > 1 else 0,
      height=dst.shape[0] if len(dst.shape) > 0 else 0,
      format='RGB',
      processing_time_us=elapsed_us
    )

  def letterbox(self, src: np.ndarray, dst_width: int, dst_height: int,
               fill_value: int = 0) -> TransformResult:
    """Add letterbox padding (HAL method)."""
    self._ensure_initialized()

    start_time = time.monotonic()

    try:
      if RGA_AVAILABLE:
        dst = rga.resize_letterbox(src, dst_width, dst_height, fill_value)
      else:
        # CPU fallback
        import cv2
        src_h, src_w = src.shape[:2]
        scale = min(dst_width / src_w, dst_height / src_h)
        new_w = int(src_w * scale)
        new_h = int(src_h * scale)
        resized = cv2.resize(src, (new_w, new_h))
        dst = np.full((dst_height, dst_width, 3), fill_value, dtype=src.dtype)
        y_off = (dst_height - new_h) // 2
        x_off = (dst_width - new_w) // 2
        dst[y_off:y_off + new_h, x_off:x_off + new_w] = resized

      elapsed_us = int((time.monotonic() - start_time) * 1e6)

      return TransformResult(
        data=dst,
        width=dst_width,
        height=dst_height,
        format='RGB',
        processing_time_us=elapsed_us
      )
    except Exception as e:
      raise RuntimeError(f"Letterbox failed: {e}")

  def normalize(self, src: np.ndarray, mean: tuple[float, float, float],
               std: tuple[float, float, float]) -> TransformResult:
    """Normalize image for NN input (HAL method)."""
    self._ensure_initialized()

    start_time = time.monotonic()

    dst = src.astype(np.float32)
    dst = (dst - np.array(mean)) / np.array(std)

    elapsed_us = int((time.monotonic() - start_time) * 1e6)

    return TransformResult(
      data=dst,
      width=src.shape[1] if len(src.shape) > 1 else 0,
      height=src.shape[0] if len(src.shape) > 0 else 0,
      format='RGB_FLOAT',
      processing_time_us=elapsed_us
    )

  def batch_resize(self, srcs: list[np.ndarray],
                  config: ResizeConfig) -> list[TransformResult]:
    """Resize multiple images (HAL method)."""
    return [self.resize(src, config) for src in srcs]

  # ========================================================================
  # Internal Helpers
  # ========================================================================

  def _ensure_initialized(self) -> None:
    """Ensure accelerator is initialized."""
    if not self._initialized:
      self.initialize()


# ============================================================================
# Backward Compatibility
# ============================================================================

def rga_resize_for_yolo(src, size=640):
  """DEPRECATED: Use resize_letterbox directly."""
  if RGA_AVAILABLE:
    return rga.resize_letterbox(src, size, size)
  else:
    import cv2
    return cv2.resize(src, (size, size))


def rga_resize_for_depth(src, size=(518, 518)):
  """DEPRECATED: Use resize directly."""
  if RGA_AVAILABLE:
    return rga.resize(src, size[0], size[1])
  else:
    import cv2
    return cv2.resize(src, size)


class MppNotAvailable(Exception):
  """Raised when MPP encoder hardware is not available."""


def RGABackend():
  """DEPRECATED."""
  raise NotImplementedError("Use RK3588Accelerator or rga module directly")


def MPPEncoderBackend():
  """DEPRECATED."""
  raise NotImplementedError("MPP encoder not yet implemented")


__all__ = [
  'RK3588Accelerator',
  'rga_resize_for_yolo',
  'rga_resize_for_depth',
  'RGABackend',
  'MPPEncoderBackend',
  'MppNotAvailable',
  'RGA_AVAILABLE',
]
