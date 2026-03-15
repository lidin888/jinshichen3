"""
Hardware Abstraction Layer (HAL) - Base Interfaces

This module defines the core abstractions for hardware interfaces across
all supported platforms (RK3588, etc.).

Design Principles:
1. Platform-agnostic: No platform-specific types or constants
2. Capability-based: Detect features, not platforms
3. Lazy initialization: HAL instances created on demand
4. Performance: Minimal overhead, direct hardware access when possible
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, TypeVar, Generic

from openpilot.system.hardware.base import HardwareCapability

if TYPE_CHECKING:
  from openpilot.system.hardware.base import HardwareBase


@dataclass(frozen=True)
class PlatformInfo:
  """Platform identification information."""

  name: str                    # Platform name (e.g., 'rk3588')
  variant: str                 # Variant (e.g., 'lubancat5', 'evb')
  soc: str                     # SoC name (e.g., 'RK3588')
  vendor: str                  # Vendor name (e.g., 'Rockchip', 'Qualcomm')

  def __str__(self) -> str:
    return f"{self.vendor} {self.soc} ({self.variant})"


@dataclass
class ResourceLimits:
  """Hardware resource limits for a platform."""

  # Memory
  total_memory_gb: float
  npu_memory_gb: float

  # Compute
  npu_tops: float              # NPU compute in TOPS
  cpu_cores: int
  big_cores: int
  little_cores: int

  # Camera
  max_camera_resolution: tuple[int, int]
  max_camera_fps: int

  # Power
  typical_power_w: float
  max_power_w: float


class HALInterface(ABC):
  """Base class for all HAL interfaces."""

  def __init__(self, hardware: HardwareBase) -> None:
    """Initialize HAL interface with hardware reference."""
    self._hardware = hardware
    self._initialized = False

  @property
  def is_initialized(self) -> bool:
    """Check if HAL interface has been initialized."""
    return self._initialized

  @abstractmethod
  def initialize(self) -> None:
    """Initialize the hardware interface.

    This should be called before using any other methods.
    Idempotent - safe to call multiple times.
    """

  @abstractmethod
  def shutdown(self) -> None:
    """Shutdown and release hardware resources.

    Should be called during cleanup to ensure proper resource release.
    """

  def _ensure_initialized(self) -> None:
    """Helper to ensure HAL is initialized before use."""
    if not self._initialized:
      self.initialize()


T = TypeVar('T', bound=HALInterface)


class HALProvider(Generic[T]):
  """Lazy provider for HAL interfaces.

  This class manages the lifecycle of HAL interfaces,
  creating them on demand and caching the instance.
  """

  def __init__(
    self,
    hardware: HardwareBase,
    interface_class: type[T],
    capability: HardwareCapability
  ) -> None:
    self._hardware = hardware
    self._interface_class = interface_class
    self._capability = capability
    self._instance: T | None = None

  @property
  def is_available(self) -> bool:
    """Check if this HAL interface is available on current hardware."""
    return self._hardware.has_capability(self._capability)

  def get(self) -> T:
    """Get HAL interface instance.

    Creates instance on first call, caches for subsequent calls.

    Raises:
      RuntimeError: If hardware doesn't support this capability
    """
    if not self.is_available:
      raise RuntimeError(
        f"Hardware does not support {self._capability.name}"
      )

    if self._instance is None:
      self._instance = self._interface_class(self._hardware)
      self._instance.initialize()

    return self._instance

  def shutdown(self) -> None:
    """Shutdown and release the HAL interface."""
    if self._instance is not None:
      self._instance.shutdown()
      self._instance = None


class HardwareCapabilities:
  """Mixin for hardware classes to provide capability queries."""

  @abstractmethod
  def get_capabilities(self) -> set[HardwareCapability]:
    """Return set of supported hardware capabilities."""

  @abstractmethod
  def get_platform_info(self) -> PlatformInfo:
    """Return platform identification information."""

  @abstractmethod
  def get_resource_limits(self) -> ResourceLimits:
    """Return hardware resource limits."""

  def has_capability(self, capability: HardwareCapability) -> bool:
    """Check if hardware supports a specific capability."""
    return capability in self.get_capabilities()

  def has_all_capabilities(self, capabilities: set[HardwareCapability]) -> bool:
    """Check if hardware supports all specified capabilities."""
    return capabilities.issubset(self.get_capabilities())

  def has_any_capability(self, capabilities: set[HardwareCapability]) -> bool:
    """Check if hardware supports any of the specified capabilities."""
    return not capabilities.isdisjoint(self.get_capabilities())


# Convenience type aliases
HAL_GPIO = HALProvider["GPIOInterface"]
HAL_CAMERA = HALProvider["CameraHAL"]
HAL_NPU = HALProvider["NPUInterface"]
HAL_GPS = HALProvider["GPSInterface"]
HAL_ACCELERATOR = HALProvider["AcceleratorInterface"]


__all__ = [
  # Enums and dataclasses
  'HardwareCapability',
  'PlatformInfo',
  'ResourceLimits',

  # Base classes
  'HALInterface',
  'HALProvider',
  'HardwareCapabilities',

  # Type aliases (forward references resolved at runtime)
  'HAL_GPIO',
  'HAL_CAMERA',
  'HAL_NPU',
  'HAL_GPS',
  'HAL_ACCELERATOR',
]
