"""
Hardware Platform Registry

This module provides platform registration and detection for all
supported hardware platforms.

Usage:
    from openpilot.system.hardware.registry import PlatformRegistry

    # Auto-detect platform
    platform = PlatformRegistry.detect()

    # Create hardware instance
    hardware = PlatformRegistry.create(platform)
"""

from __future__ import annotations

import os
from openpilot.system.hardware.base import HardwareBase


class PlatformRegistry:
  """Registry for hardware platforms.

  Supports RK3588 (base tier) and RK3576 (premium tier) platforms.
  """

  _platforms: dict[str, type[HardwareBase]] = {}
  _aliases: dict[str, str] = {}

  @classmethod
  def _is_mock_needed(cls) -> bool:
    """Check if we should use mock hardware (CI/Testing/Manual bypass)."""
    return any(os.environ.get(k) in ('1', 'true', 'True') for k in ('CI', 'TESTING', 'EOP_SKIP_HW_CHECK'))

  @classmethod
  def register(cls, name: str, hw_class: type[HardwareBase], aliases: list[str] | None = None) -> None:
    """Register a hardware platform."""
    if name in cls._platforms:
      raise ValueError(f"Platform '{name}' already registered")

    cls._platforms[name] = hw_class

    # Register aliases
    if aliases:
      for alias in aliases:
        cls._aliases[alias] = name

  @classmethod
  def unregister(cls, name: str) -> None:
    """Unregister a hardware platform."""
    if name in cls._platforms:
      del cls._platforms[name]

    # Remove aliases pointing to this platform
    cls._aliases = {alias: target for alias, target in cls._aliases.items() if target != name}

  @classmethod
  def get_registered_platforms(cls) -> list[str]:
    """Get list of registered platform names."""
    return list(cls._platforms.keys())

  @classmethod
  def is_registered(cls, name: str) -> bool:
    """Check if platform is registered."""
    return name in cls._platforms or name in cls._aliases

  @classmethod
  def detect(cls) -> str | None:
    """Auto-detect current hardware platform."""
    for name, hw_class in cls._platforms.items():
      try:
        if hw_class.detect():
          return name
      except Exception:
        continue
    return None

  @classmethod
  def create(cls, name: str | None = None, *args, **kwargs) -> HardwareBase:
    """Create hardware instance for platform.

    Supports rk3588 (base tier) and rk3576 (premium tier).
    """
    if name is None:
      name = cls.detect()
      if name is None:
        if cls._is_mock_needed():
          return cls.create('mock', *args, **kwargs)
        # No fallback to PC allowed anymore
        raise RuntimeError("Hardware detection failed. Only RK3588/RK3576 platforms are supported.")

    # Resolve alias
    if name in cls._aliases:
      name = cls._aliases[name]

    if name not in cls._platforms:
      raise RuntimeError(f"Platform '{name}' not supported. Supported: {list(cls._platforms.keys())}")

    hw_class = cls._platforms[name]
    return hw_class(*args, **kwargs)

  @classmethod
  def reset(cls) -> None:
    """Clear all registrations."""
    cls._platforms.clear()
    cls._aliases.clear()


def _auto_register() -> None:
  """Auto-register RK3588 and RK3576 platforms."""
  # Register RK3588 (base tier)
  try:
    from openpilot.system.hardware.rk3588.hardware import RK3588Hardware
    PlatformRegistry.register('rk3588', RK3588Hardware, ['rk3588s', 'rk3588s2', 'lubancat5'])
  except ImportError:
    pass

  # Register RK3576 (premium tier) - 5 cameras + telephoto
  try:
    from openpilot.system.hardware.rk3576.hardware import RK3576Hardware
    PlatformRegistry.register('rk3576', RK3576Hardware, ['rk3576-premium', 'pro-rk3576x'])
  except ImportError:
    pass

  # Register mock for CI/Tests
  try:
    from openpilot.common.hardware.rk3588.mock import MockRK3588Hardware
    PlatformRegistry.register('mock', MockRK3588Hardware)
  except ImportError:
    pass


# Auto-register on module import
_auto_register()

__all__ = ['PlatformRegistry']
