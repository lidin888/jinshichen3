"""RK3588 GPIO HAL Implementation — Linux Character Device API (v1).

Direct HAL implementation following lubancat patterns.
No wrapper layers - GPIOManager IS the HAL implementation.

Usage (HAL style):
  from openpilot.system.hardware import HARDWARE
  gpio = HARDWARE.get_gpio_hal()
  gpio.init(pin, GPIOConfig(direction=GPIODirection.OUTPUT))
  gpio.set(pin, True)

Usage (Legacy style - still works):
  from openpilot.common.hardware.rk3588.gpio import GPIOManager
  gpio = GPIOManager()
  gpio.setup(79, output=True)
  gpio.output(79, True)
"""

import os
import fcntl
import ctypes
import threading
from collections.abc import Callable

from openpilot.common.hardware.hal.gpio import (
  GPIOInterface, GPIOConfig, GPIODirection, InterruptCallback
)
from openpilot.common.hardware.rk3588.pins import gpio_number


# ============================================================================
# GPIO Character Device API Constants
# ============================================================================

GPIO_GET_LINEHANDLE_IOCTL = 0xC16CB403
GPIO_GET_LINEEVENT_IOCTL = 0xC030B404
GPIOHANDLE_GET_LINE_VALUES_IOCTL = 0xC040B408
GPIOHANDLE_SET_LINE_VALUES_IOCTL = 0xC040B409

GPIOHANDLE_REQUEST_INPUT = 0x01
GPIOHANDLE_REQUEST_OUTPUT = 0x02

GPIOEVENT_REQUEST_RISING_EDGE = 0x01
GPIOEVENT_REQUEST_FALLING_EDGE = 0x02
GPIOEVENT_REQUEST_BOTH_EDGES = 0x03

GPIOEVENT_EVENT_RISING_EDGE = 0x01
GPIOEVENT_EVENT_FALLING_EDGE = 0x02


# ============================================================================
# C Structures
# ============================================================================

class gpioevent_request(ctypes.Structure):
  _fields_ = [
    ("lineoffset", ctypes.c_uint32),
    ("handleflags", ctypes.c_uint32),
    ("eventflags", ctypes.c_uint32),
    ("consumer_label", ctypes.c_char * 32),
    ("fd", ctypes.c_int),
  ]


class gpioevent_data(ctypes.Structure):
  _fields_ = [
    ("timestamp", ctypes.c_uint64),
    ("id", ctypes.c_uint32),
  ]


class gpiohandle_request(ctypes.Structure):
  _fields_ = [
    ("lineoffsets", ctypes.c_uint32 * 64),
    ("flags", ctypes.c_uint32),
    ("default_values", ctypes.c_uint8 * 64),
    ("consumer_label", ctypes.c_char * 32),
    ("lines", ctypes.c_uint32),
    ("fd", ctypes.c_int),
  ]


class gpiohandle_data(ctypes.Structure):
  _fields_ = [
    ("values", ctypes.c_uint8 * 64),
  ]


# ============================================================================
# RK3588 GPIO HAL Implementation
# ============================================================================

class GPIOManager(GPIOInterface):
  """RK3588 GPIO HAL - Direct ioctl implementation following lubancat patterns.

  This class IS the HAL implementation - no wrapper layer.
  Inherits from GPIOInterface for cross-platform compatibility.
  """

  def __init__(self, hardware=None):
    """Initialize GPIO HAL.

    Args:
      hardware: RK3588Hardware instance (optional, for HAL compatibility)
    """
    super().__init__(hardware)
    self._chip_cache: dict[int, str] = {}
    self._line_handles: dict[int, int] = {}
    self._event_fds: dict[int, int] = {}
    self._event_threads: dict[int, threading.Thread] = {}
    self._callbacks: dict[int, InterruptCallback] = {}
    self._lock = threading.RLock()

  # ========================================================================
  # HAL Interface Methods
  # ========================================================================

  def initialize(self) -> None:
    """Initialize GPIO subsystem (HAL requirement)."""
    self._scan_chips()
    self._initialized = True

  def shutdown(self) -> None:
    """Shutdown GPIO subsystem (HAL requirement)."""
    with self._lock:
      for pin in list(self._event_fds.keys()):
        self.clear_interrupt(pin)
      for pin in list(self._line_handles.keys()):
        self.close(pin)
      self._line_handles.clear()
      self._initialized = False

  def init(self, pin, config: GPIOConfig) -> None:
    """Initialize GPIO pin with configuration (HAL method).

    Args:
      pin: Pin number or identifier
      config: GPIO configuration
    """
    self._ensure_initialized()
    pin_num = self._pin_to_number(pin)

    with self._lock:
      output = (config.direction == GPIODirection.OUTPUT)
      if not self.setup(pin_num, output):
        raise RuntimeError(f"Failed to initialize GPIO {pin_num}")

      if output and config.initial_value:
        self.output(pin_num, config.initial_value)

  def set(self, pin, value: bool) -> None:
    """Set GPIO output value (HAL method)."""
    self._ensure_initialized()
    pin_num = self._pin_to_number(pin)

    with self._lock:
      if not self.output(pin_num, value):
        raise RuntimeError(f"Failed to set GPIO {pin_num}")

  def get(self, pin) -> bool:
    """Get GPIO input value (HAL method)."""
    self._ensure_initialized()
    pin_num = self._pin_to_number(pin)
    return self.input(pin_num)

  def set_interrupt(self, pin, callback: InterruptCallback,
                   edge: str = 'rising', debounce_ms: int = 0) -> None:
    """Configure GPIO interrupt (HAL method)."""
    self._ensure_initialized()
    pin_num = self._pin_to_number(pin)

    with self._lock:
      self._callbacks[pin_num] = callback
      
      chip_path, offset = self._resolve_pin(pin_num)
      if not chip_path:
        raise RuntimeError(f"Could not resolve GPIO {pin_num}")

      try:
        fd = os.open(chip_path, os.O_RDONLY)
      except OSError:
        raise RuntimeError(f"Failed to open {chip_path}")

      req = gpioevent_request()
      req.lineoffset = offset
      req.handleflags = GPIOHANDLE_REQUEST_INPUT
      
      if edge == 'rising':
        req.eventflags = GPIOEVENT_REQUEST_RISING_EDGE
      elif edge == 'falling':
        req.eventflags = GPIOEVENT_REQUEST_FALLING_EDGE
      else:
        req.eventflags = GPIOEVENT_REQUEST_BOTH_EDGES
        
      req.consumer_label = b"openpilot_irq"

      try:
        fcntl.ioctl(fd, GPIO_GET_LINEEVENT_IOCTL, req)
        os.close(fd)
        self._event_fds[pin_num] = req.fd
        
        # Start event waiter thread
        t = threading.Thread(target=self._irq_waiter, args=(pin_num,), daemon=True, name=f"irq_{pin_num}")
        self._event_threads[pin_num] = t
        t.start()
      except OSError as e:
        os.close(fd)
        raise RuntimeError(f"Failed to set interrupt on {pin_num}: {e}")

  def _irq_waiter(self, pin: int):
    """Thread to wait for GPIO events."""
    fd = self._event_fds.get(pin)
    if fd is None: return

    while pin in self._event_fds:
      try:
        import select
        r, _, _ = select.select([fd], [], [], 1.0)
        if not r: continue
        
        event = gpioevent_data()
        os.read(fd, ctypes.sizeof(event))
        
        callback = self._callbacks.get(pin)
        if callback:
          from openpilot.common.hardware.hal.gpio import InterruptEvent, GPIOEdge
          # V1 API event IDs match our edge constants
          edge = GPIOEdge.RISING if event.id == GPIOEVENT_EVENT_RISING_EDGE else GPIOEdge.FALLING
          callback(InterruptEvent(pin=pin, timestamp_ns=event.timestamp, value=True, edge=edge))
      except Exception:
        break

  def clear_interrupt(self, pin) -> None:
    """Clear GPIO interrupt (HAL method)."""
    pin_num = self._pin_to_number(pin)

    with self._lock:
      if pin_num in self._event_fds:
        try:
          os.close(self._event_fds[pin_num])
        except OSError:
          pass
        del self._event_fds[pin_num]
      
      if pin_num in self._callbacks:
        del self._callbacks[pin_num]

  def close(self, pin) -> None:
    """Close GPIO pin (HAL method)."""
    pin_num = self._pin_to_number(pin)

    with self._lock:
      if pin_num in self._line_handles:
        try:
          os.close(self._line_handles[pin_num])
        except OSError:
          pass
        del self._line_handles[pin_num]
      if pin_num in self._callbacks:
        del self._callbacks[pin_num]

  # ========================================================================
  # LubanCat-Style Direct Methods (Legacy + Preferred)
  # ========================================================================

  def setup(self, pin: int, output: bool) -> bool:
    """Request a GPIO line handle (LubanCat pattern).

    Args:
      pin: Linux GPIO number
      output: True for output, False for input

    Returns:
      True if successful
    """
    chip_path, offset = self._resolve_pin(pin)
    if not chip_path:
      print(f"Could not resolve GPIO {pin}")
      return False

    # Close existing handle if any
    if pin in self._line_handles:
      os.close(self._line_handles[pin])
      del self._line_handles[pin]

    try:
      fd = os.open(chip_path, os.O_RDONLY)
    except OSError:
      print(f"Failed to open {chip_path}")
      return False

    req = gpiohandle_request()
    req.lineoffsets[0] = offset
    req.lines = 1
    req.flags = GPIOHANDLE_REQUEST_OUTPUT if output else GPIOHANDLE_REQUEST_INPUT
    req.consumer_label = b"openpilot_gpio"

    try:
      fcntl.ioctl(fd, GPIO_GET_LINEHANDLE_IOCTL, req)
      os.close(fd)
      self._line_handles[pin] = req.fd
      return True
    except OSError as e:
      os.close(fd)
      print(f"GPIO setup failed for pin {pin}: {e}")
      return False

  def output(self, pin: int, value: bool) -> bool:
    """Set GPIO output value (LubanCat pattern)."""
    if pin not in self._line_handles:
      print(f"GPIO {pin} not initialized")
      return False

    data = gpiohandle_data()
    data.values[0] = 1 if value else 0

    try:
      fcntl.ioctl(self._line_handles[pin], GPIOHANDLE_SET_LINE_VALUES_IOCTL, data)
      return True
    except OSError as e:
      print(f"GPIO output failed for pin {pin}: {e}")
      return False

  def input(self, pin: int) -> bool:
    """Get GPIO input value (LubanCat pattern)."""
    if pin not in self._line_handles:
      # Auto-setup as input
      if not self.setup(pin, output=False):
        return False

    data = gpiohandle_data()

    try:
      fcntl.ioctl(self._line_handles[pin], GPIOHANDLE_GET_LINE_VALUES_IOCTL, data)
      return data.values[0] != 0
    except OSError as e:
      print(f"GPIO input failed for pin {pin}: {e}")
      return False

  # ========================================================================
  # Internal Helpers
  # ========================================================================

  def _scan_chips(self):
    """Scan /sys/class/gpio to map global bases to chips."""
    try:
      for entry in os.scandir("/sys/class/gpio"):
        if entry.name.startswith("gpiochip"):
          try:
            with open(os.path.join(entry.path, "base")) as f:
              base = int(f.read().strip())
            idx = entry.name.replace("gpiochip", "")
            dev_path = f"/dev/gpiochip{idx}"
            if os.path.exists(dev_path):
              self._chip_cache[base] = dev_path
          except Exception:
            continue
    except Exception as e:
      print(f"GPIO scan failed: {e}")

  def _resolve_pin(self, pin: int) -> tuple[str | None, int]:
    """Resolve global pin number to (chip_path, offset)."""
    best_base = -1
    for base in self._chip_cache:
      if base <= pin and base > best_base:
        best_base = base

    if best_base == -1:
      return None, 0

    return self._chip_cache[best_base], pin - best_base

  def _pin_to_number(self, pin) -> int:
    """Convert pin identifier to number."""
    if isinstance(pin, int):
      return pin
    if isinstance(pin, str):
      try:
        return gpio_number(pin)
      except Exception:
        raise ValueError(f"Unknown pin name: {pin}")
    return int(pin)

  def _ensure_initialized(self) -> None:
    """Ensure GPIO is initialized."""
    if not self._initialized:
      self.initialize()


class LubanCat5PinMapping:
  """Pin mapping for LubanCat-5 BTB board."""

  @staticmethod
  def get_pin_number(name: str) -> int:
    """Get Linux GPIO number by name."""
    mapping = {
      # GPS Pins (Direct SoC GPIO)
      'GNSS_PWR_EN': 52,      # GPIO1_C4
      'UBLOX_RST_N': 30,      # GPIO0_D6
      'UBLOX_SAFEBOOT_N': 29,  # GPIO0_D5

      # Camera Pins
      'CAM0_PWR_EN': 106,     # GPIO3_B2
      'CAM0_RST_N': 107,      # GPIO3_B3

      # IMU
      'IMU_INT': 27,          # GPIO0_D3
    }
    if name not in mapping:
      raise ValueError(f"Unknown pin name for LubanCat-5: {name}")
    return mapping[name]


# ============================================================================
# Backward Compatibility Alias
# ============================================================================

# For code that imports directly
RK3588GPIO = GPIOManager

__all__ = ['GPIOManager', 'RK3588GPIO', 'LubanCat5PinMapping']
