import os
from abc import abstractmethod, ABC
from dataclasses import dataclass, fields
from enum import Enum, auto

from cereal import log

NetworkType = log.DeviceState.NetworkType
NetworkStrength = log.DeviceState.NetworkStrength


class HardwareCapability(Enum):
  """Hardware capabilities that can be queried across platforms."""

  # Compute
  NPU = auto()                 # Neural Processing Unit
  GPU = auto()                 # Graphics Processing Unit
  DSP = auto()                 # Digital Signal Processor

  # I/O
  GPIO = auto()                # General Purpose I/O
  CAN = auto()                 # CAN bus
  SPI = auto()                 # SPI interface
  I2C = auto()                 # I2C interface
  UART = auto()                # UART interface

  # Video/Camera
  CAMERA_MIPI = auto()         # MIPI-CSI camera interface
  CAMERA_USB = auto()          # USB camera support
  V4L2 = auto()                # Video4Linux2 support
  RGA = auto()                 # 2D Raster Graphic Acceleration

  # Positioning
  GPS = auto()                 # GPS/GNSS
  RTK = auto()                 # Real-Time Kinematic

  # Storage
  EMMC = auto()                # eMMC storage
  NVME = auto()                # NVMe SSD
  SD_CARD = auto()             # SD card
  STORAGE = auto()             # Generic storage management

  # Network
  ETHERNET = auto()            # Wired Ethernet
  WIFI = auto()                # WiFi
  BLUETOOTH = auto()           # Bluetooth
  CELLULAR = auto()            # Cellular modem

  # Power
  PMIC = auto()                # Power Management IC
  BATTERY = auto()             # Battery monitoring

  # Thermal
  TEMP_SENSORS = auto()        # Temperature sensors
  FAN_CONTROL = auto()         # Fan speed control

  # Security
  TEE = auto()                 # Trusted Execution Environment
  HSM = auto()                 # Hardware Security Module
  SECURE_BOOT = auto()         # Secure boot support


class LPAError(RuntimeError):
  pass


class LPAProfileNotFoundError(LPAError):
  pass


@dataclass
class Profile:
  iccid: str
  nickname: str
  enabled: bool
  provider: str


@dataclass
class ThermalZone:
  # a zone from /sys/class/thermal/thermal_zone*
  name: str  # a.k.a type
  scale: float = 1000.0  # scale to get degrees in C
  zone_number = -1

  def read(self) -> float:
    if self.zone_number < 0:
      for n in os.listdir("/sys/devices/virtual/thermal"):
        if not n.startswith("thermal_zone"):
          continue
        with open(os.path.join("/sys/devices/virtual/thermal", n, "type")) as f:
          if f.read().strip() == self.name:
            self.zone_number = int(n.removeprefix("thermal_zone"))
            break

    try:
      with open(f"/sys/devices/virtual/thermal/thermal_zone{self.zone_number}/temp") as f:
        return int(f.read()) / self.scale
    except FileNotFoundError:
      return 0


@dataclass
class ThermalConfig:
  cpu: list[ThermalZone] | None = None
  gpu: list[ThermalZone] | None = None
  dsp: ThermalZone | None = None
  pmic: list[ThermalZone] | None = None
  memory: ThermalZone | None = None
  intake: ThermalZone | None = None
  exhaust: ThermalZone | None = None
  case: ThermalZone | None = None

  def get_msg(self):
    ret = {}
    for f in fields(ThermalConfig):
      v = getattr(self, f.name)
      if v is not None:
        if isinstance(v, list):
          ret[f.name + "TempC"] = [x.read() for x in v]
        else:
          ret[f.name + "TempC"] = v.read()
    return ret


class LPABase(ABC):
  @abstractmethod
  def list_profiles(self) -> list[Profile]:
    pass

  @abstractmethod
  def get_active_profile(self) -> Profile | None:
    pass

  @abstractmethod
  def delete_profile(self, iccid: str) -> None:
    pass

  @abstractmethod
  def download_profile(self, qr: str, nickname: str | None = None) -> None:
    pass

  @abstractmethod
  def nickname_profile(self, iccid: str, nickname: str) -> None:
    pass

  @abstractmethod
  def switch_profile(self, iccid: str) -> None:
    pass


class HardwareBase(ABC):
  # HAL provider instances (lazy initialization)
  _hal_gpio = None
  _hal_camera = None
  _hal_npu = None
  _hal_gps = None
  _hal_accelerator = None
  _hal_storage = None

  @staticmethod
  def get_cmdline() -> dict[str, str]:
    with open('/proc/cmdline') as f:
      cmdline = f.read()
    return {kv[0]: kv[1] for kv in [s.split('=') for s in cmdline.split(' ')] if len(kv) == 2}

  @staticmethod
  def read_param_file(path, parser, default=0):
    try:
      with open(path) as f:
        return parser(f.read())
    except Exception:
      return default

  def booted(self) -> bool:
    return True

  @staticmethod
  @abstractmethod
  def detect() -> bool:
    """Detect if this hardware platform is present.

    Returns:
      True if this platform is detected, False otherwise
    """

  @abstractmethod
  def reboot(self, reason=None):
    pass

  @abstractmethod
  def uninstall(self):
    pass

  @abstractmethod
  def get_os_version(self):
    pass

  @abstractmethod
  def get_device_type(self):
    pass

  def get_calibration_pitch_limits(self) -> tuple[float, float]:
    """Get camera pitch limits for calibration.

    Returns:
      Tuple of (min_pitch, max_pitch) in radians
    """
    # Default limits for most devices
    return (-0.09074112085129739, 0.17)

  def get_preferred_display_resolution(self) -> tuple[int, int] | None:
    """Get preferred display resolution for this platform.

    Returns:
      Tuple of (width, height) or None to use default
    """
    # Default: None (use system default or auto-detect)
    return None

  @abstractmethod
  def get_imei(self, slot) -> str:
    pass

  @abstractmethod
  def get_serial(self):
    pass

  @abstractmethod
  def get_network_info(self):
    pass

  @abstractmethod
  def get_network_type(self):
    pass

  @abstractmethod
  def get_sim_info(self):
    pass

  @abstractmethod
  def get_sim_lpa(self) -> LPABase:
    pass

  @abstractmethod
  def get_network_strength(self, network_type):
    pass

  def get_network_metered(self, network_type) -> bool:
    return network_type not in (NetworkType.none, NetworkType.wifi, NetworkType.ethernet)

  @staticmethod
  def set_bandwidth_limit(upload_speed_kbps: int, download_speed_kbps: int) -> None:
    pass

  @abstractmethod
  def get_current_power_draw(self):
    pass

  @abstractmethod
  def get_som_power_draw(self):
    pass

  @abstractmethod
  def shutdown(self):
    pass

  def get_thermal_config(self):
    return ThermalConfig()

  def set_display_power(self, on: bool):
    pass

  @abstractmethod
  def set_screen_brightness(self, percentage):
    pass

  @abstractmethod
  def get_screen_brightness(self):
    pass

  @abstractmethod
  def set_power_save(self, powersave_enabled):
    pass

  @abstractmethod
  def get_gpu_usage_percent(self):
    pass

  def get_modem_version(self):
    return None

  @abstractmethod
  def get_modem_temperatures(self):
    pass

  # --- Device-specific helpers ---
  def get_can_interfaces(self) -> list[str]:
    return []

  def configure_can_interface(self, interface: str, bitrate: int, fd: bool = False) -> bool:
    return True

  def get_can_bitrate(self) -> int:
    return 500000

  def get_can_interface_status(self) -> dict[str, dict[str, bool]]:
    return {}

  def get_camera_configs(self) -> list[dict[str, str]]:
    return []

  def set_gps_power(self, enabled: bool) -> None:
    pass

  def get_sensor_i2c_bus(self) -> int:
    return 0

  def get_sensors(self) -> list:
    """Get list of sensors to poll (V4L2-like abstraction for sensors).

    Returns:
      List of (Sensor, service_name, interrupt_enabled) tuples
    """
    return []

  @abstractmethod
  def initialize_hardware(self):
    pass

  def configure_modem(self):
    pass

  def reboot_modem(self):
    pass

  @abstractmethod
  def get_networks(self):
    pass

  def has_internal_panda(self) -> bool:
    return False

  def reset_internal_panda(self):
    pass

  def recover_internal_panda(self):
    pass

  def get_modem_data_usage(self):
    return -1, -1

  # ============================================================================
  # Hardware Abstraction Layer (HAL) Methods
  # ============================================================================

  # --- Capability Detection ---

  def get_capabilities(self) -> set:
    """Get set of supported hardware capabilities.

    Returns:
      Set of HardwareCapability values
    """

    # Base implementation returns empty set
    # Platforms should override to return their capabilities
    return set()

  def has_capability(self, capability) -> bool:
    """Check if hardware supports a specific capability.

    Args:
      capability: HardwareCapability to check

    Returns:
      True if supported, False otherwise
    """
    return capability in self.get_capabilities()

  def has_npu(self) -> bool:
    """Check if hardware has NPU — on-chip RK3588 or optional PCIe accelerator (AX650N/Hailo)."""
    if self.has_capability(HardwareCapability.NPU):
      return True
    return self.has_pcie_accelerator()

  def has_gpio(self) -> bool:
    """Check if hardware has GPIO."""
    return self.has_capability(HardwareCapability.GPIO)

  def has_accelerator(self) -> bool:
    """Check if hardware has 2D/3D accelerator."""
    return self.has_capability(HardwareCapability.RGA) or self.has_capability(HardwareCapability.GPU)

  # --- HAL Provider Methods ---

  def get_gpio_hal(self):
    """Get GPIO HAL interface.

    Returns:
      GPIOInterface instance

    Raises:
      RuntimeError: If GPIO not available on this platform
    """
    if self._hal_gpio is None:
      if not self.has_capability(HardwareCapability.GPIO):
        raise RuntimeError("GPIO not available on this platform")
      self._hal_gpio = self._create_gpio_hal()
    return self._hal_gpio

  def get_camera_hal(self):
    """Get Camera HAL interface.

    Returns:
      CameraHAL instance

    Raises:
      RuntimeError: If camera not available
    """
    if self._hal_camera is None:
      if not self.has_capability(HardwareCapability.CAMERA_MIPI) and not self.has_capability(HardwareCapability.CAMERA_USB):
        raise RuntimeError("Camera not available on this platform")
      self._hal_camera = self._create_camera_hal()
    return self._hal_camera

  def get_npu_hal(self):
    """Get NPU HAL — prefers PCIe accelerator (AX650N/Hailo) over on-chip RK3588 NPU.

    Returns:
      NPUInterface instance

    Raises:
      RuntimeError: If no NPU available
    """
    if self._hal_npu is None:
      # Prefer PCIe accelerator when present (AX650N 72 TOPS, Hailo-8 26 TOPS > RK3588 6 TOPS)
      try:
        from openpilot.common.hardware.pcie.detector import get_pcie_accelerator_npu
        pcie_npu = get_pcie_accelerator_npu()
        if pcie_npu is not None:
          pcie_npu.initialize()
          self._hal_npu = pcie_npu
          return self._hal_npu
      except Exception:
        pass
      # Fall back to on-chip RK3588 NPU
      if not self.has_capability(HardwareCapability.NPU):
        raise RuntimeError("No NPU available (neither PCIe accelerator nor platform NPU)")
      self._hal_npu = self._create_npu_hal()
    return self._hal_npu

  def get_pcie_npu_hal(self):
    """Get PCIe accelerator NPU directly (AX650N or Hailo-8), bypassing on-chip NPU."""
    from openpilot.common.hardware.pcie.detector import get_pcie_accelerator_npu
    pcie_npu = get_pcie_accelerator_npu()
    if pcie_npu is None:
      raise RuntimeError("No PCIe accelerator detected (AX650N or Hailo-8 not present)")
    pcie_npu.initialize()
    return pcie_npu

  def has_pcie_accelerator(self) -> bool:
    """Check if optional PCIe accelerator (AX650N or Hailo-8) is present on the BTB connector."""
    try:
      from openpilot.common.hardware.pcie.detector import PCIeAcceleratorDetector
      return PCIeAcceleratorDetector.detect().name != 'NONE'
    except Exception:
      return False

  def get_gps_hal(self):
    """Get GPS HAL interface."""
    if self._hal_gps is None:
      if not self.has_capability(HardwareCapability.GPS):
        raise RuntimeError("GPS not available on this platform")
      self._hal_gps = self._create_gps_hal()
    return self._hal_gps

  def get_accelerator_hal(self):
    """Get Accelerator HAL interface."""
    if self._hal_accelerator is None:
      if not self.has_accelerator():
        raise RuntimeError("Accelerator not available on this platform")
      self._hal_accelerator = self._create_accelerator_hal()
    return self._hal_accelerator

  def get_storage_hal(self):
    """Get Storage HAL interface."""
    if self._hal_storage is None:
      if not self.has_capability(HardwareCapability.STORAGE):
        raise RuntimeError("Storage management not available on this platform")
      self._hal_storage = self._create_storage_hal()
    return self._hal_storage

  def get_pin_mapping(self):
    """Get pin mapping for this platform."""
    if not self.has_gpio():
      raise RuntimeError("GPIO not available on this platform")
    return self._get_pin_mapping()

  # --- HAL Factory Methods (platform-specific, override in subclass) ---
  # These are non-abstract: only RK3588Hardware overrides them.
  # Will be removed entirely when the HAL abstraction layer is collapsed (Phase 5).

  def _create_gpio_hal(self):
    return None

  def _create_camera_hal(self):
    return None

  def _create_npu_hal(self):
    return None

  def _create_gps_hal(self):
    return None

  def _create_accelerator_hal(self):
    return None

  def _create_storage_hal(self):
    return None

  def _get_pin_mapping(self):
    return {}

  # --- Platform Info ---

  def get_platform_info(self):
    """Get basic platform identification. Returns a simple dict."""
    return {"name": self.get_device_type(), "variant": "unknown", "soc": "unknown"}

  def get_resource_limits(self):
    """Get hardware resource limits. Returns a simple dict."""
    return {
      "total_memory_gb": 4.0,
      "npu_tops": 0.0,
      "cpu_cores": 8,
    }
