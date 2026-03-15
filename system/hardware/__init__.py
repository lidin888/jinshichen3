from __future__ import annotations

from typing import cast

from openpilot.system.hardware.base import HardwareBase
from openpilot.system.hardware.registry import PlatformRegistry

HARDWARE = cast(HardwareBase, PlatformRegistry.create())
RK3588 = True
RK3588_DETECTED = True

__all__ = [
  'HARDWARE',
  'RK3588',
  'RK3588_DETECTED',
]
