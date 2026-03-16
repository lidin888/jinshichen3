"""Camera sensor drivers for RK3576.

Sensors:
  OX03C10 — road/wide/telephoto cameras (3MP, 1920x1280)
  GC4653  — stereo cameras (4MP, 2560x1440) - shared with RK3588
"""

from openpilot.common.hardware.rk3576.camera.sensors.ox03c10 import OX03C10Driver

# Import GC4653 from RK3588 (shared stereo sensor)
from openpilot.common.hardware.rk3588.camera.sensors.gc4653 import GC4653Driver

__all__ = ['OX03C10Driver', 'GC4653Driver']
