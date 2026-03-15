"""
GPIO Hardware Abstraction Layer (HAL)

This module provides a platform-agnostic interface for GPIO operations.
All platform-specific GPIO implementations must conform to this interface.

Example Usage:
    from openpilot.system.hardware import HARDWARE

    gpio = HARDWARE.get_gpio_hal()
    pins = HARDWARE.get_pin_mapping()

    # Output
    gpio.init(pins.LED, output=True)
    gpio.set(pins.LED, True)

    # Input with interrupt
    gpio.init(pins.BUTTON, output=False)
    gpio.set_interrupt(pins.BUTTON, on_button_press, edge='rising')
"""

from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from collections.abc import Callable

from openpilot.common.hardware.hal.base import HALInterface


class GPIOEdge(Enum):
  """GPIO interrupt edge types."""
  RISING = auto()      # Low to high transition
  FALLING = auto()     # High to low transition
  BOTH = auto()        # Either transition
  NONE = auto()        # No interrupt


class GPIODirection(Enum):
  """GPIO pin direction."""
  INPUT = auto()
  OUTPUT = auto()


class GPIOPull(Enum):
  """GPIO pull-up/pull-down configuration."""
  NONE = auto()
  UP = auto()
  DOWN = auto()


@dataclass
class GPIOConfig:
  """GPIO pin configuration.

  Attributes:
    direction: Input or output
    pull: Pull-up/pull-down configuration
    initial_value: Initial value for output pins
    debounce_ms: Debounce time in milliseconds for inputs
  """
  direction: GPIODirection = GPIODirection.INPUT
  pull: GPIOPull = GPIOPull.NONE
  initial_value: bool = False
  debounce_ms: int = 0


@dataclass(frozen=True)
class InterruptEvent:
  """GPIO interrupt event data.

  Attributes:
    pin: Physical pin number that triggered
    timestamp_ns: Timestamp in nanoseconds
    value: Current pin value
    edge: Type of edge that triggered
  """
  pin: int
  timestamp_ns: int
  value: bool
  edge: GPIOEdge


# Type alias for interrupt callbacks
InterruptCallback = Callable[[InterruptEvent], None]


class GPIOInterface(HALInterface):
  """Hardware-agnostic GPIO interface.

  This abstract class defines the contract for GPIO operations across
  all platforms. Platform implementations must override all abstract
  methods.

  Thread Safety:
    All methods should be thread-safe. Implementations must handle
    synchronization internally.

  Error Handling:
    Methods should raise RuntimeError for hardware errors and
    ValueError for invalid parameters.
  """

  @abstractmethod
  def init(self, pin: int, config: GPIOConfig | None = None) -> None:
    """Initialize a GPIO pin.

    Args:
      pin: Physical pin number (platform-specific)
      config: Pin configuration. If None, defaults to input with no pull.

    Raises:
      ValueError: If pin number is invalid
      RuntimeError: If GPIO hardware is unavailable

    Example:
      gpio.init(17, GPIOConfig(direction=GPIODirection.OUTPUT))
    """

  @abstractmethod
  def deinit(self, pin: int) -> None:
    """Deinitialize a GPIO pin and release resources.

    Args:
      pin: Physical pin number

    This should be called when a pin is no longer needed to allow
    the hardware to enter low-power states.
    """

  @abstractmethod
  def set(self, pin: int, value: bool) -> None:
    """Set GPIO output value.

    Args:
      pin: Physical pin number
      value: True for high, False for low

    Raises:
      RuntimeError: If pin is not configured as output
    """

  @abstractmethod
  def get(self, pin: int) -> bool:
    """Read GPIO input value.

    Args:
      pin: Physical pin number

    Returns:
      True if pin is high, False if low

    Raises:
      RuntimeError: If pin is not initialized
    """

  @abstractmethod
  def toggle(self, pin: int) -> bool:
    """Toggle GPIO output value.

    Args:
      pin: Physical pin number

    Returns:
      New value after toggle

    Raises:
      RuntimeError: If pin is not configured as output
    """

  @abstractmethod
  def set_interrupt(
    self,
    pin: int,
    callback: InterruptCallback,
    edge: GPIOEdge = GPIOEdge.BOTH,
    debounce_ms: int = 0
  ) -> None:
    """Set up interrupt handler for a pin.

    Args:
      pin: Physical pin number
      callback: Function to call on interrupt
      edge: Which edge(s) trigger the interrupt
      debounce_ms: Software debounce time in milliseconds

    Raises:
      RuntimeError: If interrupts are not available or pin in use

    Note:
      Callbacks may be called from interrupt context. Keep them short
      and defer heavy work to a separate thread.
    """

  @abstractmethod
  def clear_interrupt(self, pin: int) -> None:
    """Remove interrupt handler from a pin.

    Args:
      pin: Physical pin number
    """

  @abstractmethod
  def get_supported_pins(self) -> list[int]:
    """Return list of supported GPIO pin numbers.

    Returns:
      List of valid pin numbers for this platform
    """

  @abstractmethod
  def is_pin_initialized(self, pin: int) -> bool:
    """Check if a pin has been initialized.

    Args:
      pin: Physical pin number

    Returns:
      True if pin is initialized, False otherwise
    """

  def initialize(self) -> None:
    """Initialize GPIO subsystem.

    Platform implementations should:
    1. Open GPIO character device or sysfs interface
    2. Allocate necessary resources
    3. Set up interrupt handling infrastructure
    """
    self._initialized = True

  def shutdown(self) -> None:
    """Shutdown GPIO subsystem.

    Platform implementations should:
    1. Clear all interrupts
    2. Deinitialize all pins
    3. Close GPIO interfaces
    4. Release resources
    """
    self._initialized = False


class PinMapping:
  """Logical to physical pin mapping for a specific platform.

  This class provides named constants for pins on a specific board.
  Different boards using the same SoC may have different pin mappings.

  Example:
    class LubanCat5PinMapping(PinMapping):
      LED = 17
      BUTTON = 27
      GPS_RESET = 22
  """

  @classmethod
  def get_pin_number(cls, logical_name: str) -> int:
    """Convert logical pin name to physical number.

    Args:
      logical_name: Name of the pin (e.g., 'LED', 'GPS_RESET')

    Returns:
      Physical pin number

    Raises:
      AttributeError: If pin name doesn't exist

    Example:
      pin = mapping.get_pin_number('LED')  # Returns 17
    """
    if not hasattr(cls, logical_name):
      raise AttributeError(f"Pin '{logical_name}' not defined in {cls.__name__}")
    return getattr(cls, logical_name)

  @classmethod
  def get_all_pins(cls) -> dict[str, int]:
    """Get all defined pins.

    Returns:
      Dictionary mapping pin names to physical numbers
    """
    return {
      name: value
      for name, value in cls.__dict__.items()
      if not name.startswith('_') and isinstance(value, int)
    }


__all__ = [
  # Enums
  'GPIOEdge',
  'GPIODirection',
  'GPIOPull',

  # Dataclasses
  'GPIOConfig',
  'InterruptEvent',

  # Classes
  'GPIOInterface',
  'PinMapping',

  # Types
  'InterruptCallback',
]
