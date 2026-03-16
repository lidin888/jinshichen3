"""
RK3576 Camera HAL

5-camera hardware abstraction for RK3576 Premium:
- Road camera (8mm, primary)
- Wide road camera (8mm, context)
- Stereo left (8mm, depth)
- Stereo right (8mm, depth)
- Telephoto camera (16mm, long-range 150-300m)
"""

from openpilot.common.hardware.rk3576.camera.hal import RK3576CameraHAL
from openpilot.common.hardware.rk3576.camera.csi import RK3576CSI
from openpilot.common.hardware.rk3576.camera.sensors.ox03c10 import OX03C10Driver

__all__ = [
    'RK3576CameraHAL',
    'RK3576CSI',
    'OX03C10Driver',
]
