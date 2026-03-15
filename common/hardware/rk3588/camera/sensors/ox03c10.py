"""OX03C10 sensor driver for RK3588 camera HAL.

Provides sensor-specific control and configuration for OX03C10
automotive-grade image sensor with HDR support via V4L2.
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
class OX03C10Config:
    """OX03C10 sensor configuration."""
    resolution: str = "1920x1080"
    fps: int = 30
    hdr_mode: bool = True
    exposure_time: float = 10.0  # milliseconds
    analog_gain: float = 1.0
    digital_gain: float = 1.0
    black_level: int = 64
    white_balance: str = "auto"
    noise_reduction: str = "high"
    sharpness: str = "medium"


class OX03C10Driver:
    """Driver for OX03C10 automotive image sensor via V4L2."""

    def __init__(self, camera: V4L2Camera):
        self.camera = camera
        self.device_path = camera.config.device_path
        self.config = OX03C10Config()
        self.is_initialized = False

    def initialize(self) -> bool:
        """Initialize OX03C10 sensor via V4L2."""
        if self.camera.fd < 0:
            return False

        # Disable auto exposure to allow manual control from OpenPilot AE
        # 1 = Manual Mode, 3 = Aperture Priority (often used for Auto)
        self.camera.set_control(V4L2_CID_EXPOSURE_AUTO, 1)

        self.is_initialized = True
        return True

    def set_exposure(self, exposure_time: float) -> bool:
        """Set exposure time in milliseconds."""
        if not self.is_initialized:
            return False

        self.config.exposure_time = exposure_time
        # Rockchip ISP typically uses 100us units for ABSOLUTE_EXPOSURE
        v4l2_val = int(exposure_time * 10) 
        return self.camera.set_control(V4L2_CID_EXPOSURE_ABSOLUTE, v4l2_val)

    def set_gain(self, analog_gain: float, digital_gain: float = 1.0) -> bool:
        """Set analog gain."""
        if not self.is_initialized:
            return False

        self.config.analog_gain = analog_gain
        # Rockchip ISP driver typically maps gain to 0-255 or similar integer range
        v4l2_val = int((analog_gain - 1.0) * 16.0)
        return self.camera.set_control(V4L2_CID_GAIN, v4l2_val)

    def get_info(self) -> dict[str, Any]:
        return {
            'sensor_type': 'OX03C10',
            'exposure_time': self.config.exposure_time,
            'analog_gain': self.config.analog_gain,
        }
