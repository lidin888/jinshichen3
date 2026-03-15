"""GC4653 sensor driver for RK3588 camera HAL.

Galaxycore GC4653: 1/3.06" 4MP CMOS, 2560x1440 @ 30fps
- MIPI CSI-2: 2 lanes, 648 Mbps/lane (324 MHz link freq)
- ISP output (via RKAIQ): NV12 YCbCr 4:2:0 via V4L2.
"""

from typing import Any
from dataclasses import dataclass
from openpilot.common.hardware.rk3588.camera.v4l2 import (
    V4L2Camera,
    V4L2_CID_EXPOSURE_ABSOLUTE,
    V4L2_CID_GAIN,
    V4L2_CID_EXPOSURE_AUTO,
)


@dataclass
class GC4653Config:
  """GC4653 sensor configuration."""
  resolution: str = "2560x1440"
  fps: int = 30
  exposure_time: float = 16.7   # ms (1/60s default)
  analog_gain: float = 1.0
  digital_gain: float = 1.0
  black_level: int = 64
  white_balance: str = "auto"
  sync_mode: str = "standalone"  # "standalone" | "master" | "slave"


class GC4653Driver:
  """Driver for GC4653 2K image sensor via V4L2."""

  # Sensor capabilities
  NATIVE_WIDTH = 2560
  NATIVE_HEIGHT = 1440
  NATIVE_FPS = 30

  def __init__(self, camera: V4L2Camera, sync_mode: str = "standalone"):
    self.camera = camera
    self.device_path = camera.config.device_path
    self.config = GC4653Config(sync_mode=sync_mode)
    self.is_initialized = False

  def initialize(self) -> bool:
    """Initialize sensor via V4L2 subdevice or RKAIQ pipeline."""
    if self.camera.fd < 0:
      return False
    
    # Disable auto exposure
    self.camera.set_control(V4L2_CID_EXPOSURE_AUTO, 1) # Manual
    
    self.is_initialized = True
    return True

  def get_frame_size(self) -> tuple[int, int]:
    return self.NATIVE_WIDTH, self.NATIVE_HEIGHT

  def set_exposure(self, exposure_ms: float) -> bool:
    self.config.exposure_time = exposure_ms
    v4l2_val = int(exposure_ms * 10)
    return self.camera.set_control(V4L2_CID_EXPOSURE_ABSOLUTE, v4l2_val)

  def set_gain(self, analog_gain: float, digital_gain: float = 1.0) -> bool:
    self.config.analog_gain = analog_gain
    v4l2_val = int((analog_gain - 1.0) * 16.0)
    return self.camera.set_control(V4L2_CID_GAIN, v4l2_val)

  def get_info(self) -> dict[str, Any]:
    return {
      'sensor_type': 'GC4653',
      'exposure_time': self.config.exposure_time,
      'analog_gain': self.config.analog_gain,
      'sync_mode': self.config.sync_mode,
    }

  def close(self) -> None:
    self.is_initialized = False
