"""
RK3576 Camera HAL

5-camera hardware abstraction for RK3576 Premium:
- Road camera (OX03C10, 8mm, primary)
- Wide road camera (OX03C10, 1.7mm, ultra-wide)
- Stereo left (GC4653, 3.6mm, depth)
- Stereo right (GC4653, 3.6mm, depth)
- Telephoto camera (OX03C10, 16mm, long-range 150-300m)
"""

from openpilot.common.hardware.rk3576.camera.hal import RK3576CameraHAL
from openpilot.common.hardware.rk3576.camera.csi import RK3576CSI
from openpilot.common.hardware.rk3576.camera.sensors.ox03c10 import OX03C10Driver
from openpilot.common.hardware.rk3588.camera.sensors.gc4653 import GC4653Driver

__all__ = [
    'RK3576CameraHAL',
    'RK3576CSI',
    'OX03C10Driver',
    'GC4653Driver',
]
