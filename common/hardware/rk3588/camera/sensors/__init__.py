"""Sensor drivers for RK3588 camera HAL.

Supported sensors:
  OX03C10 — road/wide cameras (CSI0, 2-lane, 1928x1208 @ 20fps)
  GC4653  — stereo cameras (DPHY0/DPHY1, 2-lane, 2560x1440 @ 30fps)
"""

from openpilot.common.hardware.rk3588.camera.sensors.ox03c10 import OX03C10Driver
from openpilot.common.hardware.rk3588.camera.sensors.gc4653 import GC4653Driver

__all__ = [
  'OX03C10Driver',
  'GC4653Driver',
]
