"""
RK3576 Hardware Abstraction Layer

Complete hardware abstraction for RK3576 SoC following lubancat patterns.
RK3576 is the premium tier platform with 5-camera support (including telephoto).

Key Differences from RK3588:
- 5x OX03C10 cameras (vs 4x on RK3588)
- 16mm telephoto camera for long-range detection (150-300m)
- Same 6 TOPS NPU (3 cores)
- 9.3-inch 1600x600 display support (vs 7-inch on RK3588)
- 160mm stereo baseline (vs 80mm on RK3588)

Reference: RK3576_SDK from RongPin (rp-rk3576/pro-rk3576x)
"""

from openpilot.common.hardware.rk3576.config import RK3576Config
from openpilot.common.hardware.rk3576.hardware import RK3576Hardware
from openpilot.common.hardware.rk3576.npu import RK3576NPU
from openpilot.common.hardware.rk3576.camera import RK3576CameraHAL
from openpilot.common.hardware.rk3576.gpio import RK3576GPIO
from openpilot.common.hardware.rk3576.pins import RK3576Pins

__all__ = [
    'RK3576Config',
    'RK3576Hardware',
    'RK3576NPU',
    'RK3576CameraHAL',
    'RK3576GPIO',
    'RK3576Pins',
]
