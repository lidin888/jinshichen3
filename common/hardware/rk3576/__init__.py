"""
RK3576 Hardware Abstraction Layer

Complete hardware abstraction for RK3576 SoC following Ubuntu/Linux standards.
RK3576 is the premium tier platform with 5-camera support (including telephoto).

Key Differences from RK3588:
- 5x cameras (vs 4x on RK3588)
  * Road: OX03C10, 8mm (120° FOV)
  * Wide: OX03C10, 1.7mm (150° FOV) - ultra-wide
  * Stereo L/R: GC4653, 3.6mm (110° FOV) - same sensor as RK3588
  * Telephoto: OX03C10, 16mm (20° FOV, 150-300m range)
- 16mm telephoto camera for long-range detection (150-300m)
- Same 6 TOPS NPU (3 cores) - IDENTICAL to RK3588
- Mali-G52 GPU (vs Mali-G610 on RK3588)
- 9.3-inch 1600x600 display support (vs 7-inch on RK3588)
- 160mm stereo baseline (vs 60mm on RK3588)
- 8GB LPDDR4X RAM (same as RK3588)

GPIO/UART pins are DIFFERENT from RK3588 - see pins.py for mappings.

Reference: Ubuntu Standard Linux interfaces (NOT vendor-specific)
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
