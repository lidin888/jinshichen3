"""
RK3576 Hardware Platform

Premium tier hardware platform with 5-camera array including telephoto.
RK3576 is similar to RK3588 but with:
- Mali-G52 GPU (vs Mali-G610 on RK3588)
- 5 cameras including 16mm telephoto (vs 4 on RK3588)
- 160mm stereo baseline (vs 80mm on RK3588)
- 9.3-inch 1600x600 display (vs 7-inch on RK3588)
"""

import os
import random
import subprocess
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

from cereal import log
from openpilot.system.hardware.base import HardwareBase, LPABase

if TYPE_CHECKING:
  pass


@lru_cache
def _cloudlog():
  from openpilot.common.swaglog import cloudlog as _cloudlog
  return _cloudlog


NetworkType = log.DeviceState.NetworkType
NetworkStrength = log.DeviceState.NetworkStrength


class RK3576Hardware(HardwareBase):
  """RK3576 premium hardware platform with 5-camera telephoto array"""

  # RK3576 uses Mali-G52 GPU (different from RK3588's Mali-G610)
  GPU_GOV_PATH = "/sys/class/devfreq/ffc30000.gpu/governor"
  GPU_FREQ_PATH = "/sys/class/devfreq/ffc30000.gpu/userspace/set_freq"
  
  # NPU is same as RK3588 (6 TOPS, 3 cores)
  NPU_GOV_PATH = "/sys/class/devfreq/fdab0000.npu/governor"
  NPU_FREQ_PATH = "/sys/class/devfreq/fdab0000.npu/userspace/set_freq"
  
  # DMC (DDR) same as RK3588
  DMC_GOV_PATH = "/sys/class/devfreq/dmc/governor"
  DMC_FREQ_PATH = "/sys/class/devfreq/dmc/userspace/set_freq"

  def __init__(self, detected: bool | None = None):
    super().__init__()
    variant = self._detect_rk3576_variant()
    self.detected = detected if detected is not None else variant != 'Unknown'
    self.device_variant = variant
    self.hardware_capabilities = self._probe_hardware_capabilities()
    self._can_bitrate = int(os.getenv("RK3576_CAN_BITRATE", "500000"))
    can_env = os.getenv("RK3576_CAN_INTERFACES", "can0,can1")
    self._can_interface_hints = [iface.strip() for iface in can_env.split(',') if iface.strip()]
    self._sensor_i2c_bus = int(os.getenv("RK3576_SENSOR_I2C_BUS", "6"))

    # Camera Topology (RK3576 Premium):
    # - Road: OX03C10 on CSI0 (8mm lens) -> /dev/video0
    # - Wide: OX03C10 on CSI1 (1.7mm lens) -> /dev/video1
    # - Stereo Left: GC4653 on CSI2 (3.6mm lens) -> /dev/video22
    # - Stereo Right: GC4653 on CSI2 (3.6mm lens) -> /dev/video31
    # - Telephoto: OX03C10 on CSI3 (16mm lens) -> /dev/video4 (NEW)
    # Stereo baseline: 160mm (vs 80mm on RK3588)
    self._camera_defaults: list[dict[str, str]] = [
      {
        "msg": "roadCameraState",
        "stream": "road",
        "device": os.getenv("RK3576_ROAD_CAM", "/dev/video0"),
        "id": "road_camera",
        "sensor": os.getenv("RK3576_ROAD_SENSOR", "OX03C10"),
        "mipi_lanes": int(os.getenv("RK3576_ROAD_MIPI_LANES", "4")),
        "dphy": int(os.getenv("RK3576_ROAD_DPHY", "0")),
        "lens_focal_mm": float(os.getenv("RK3576_ROAD_FOCAL_MM", "8.0")),
        "width": int(os.getenv("RK3576_ROAD_WIDTH", "1920")),
        "height": int(os.getenv("RK3576_ROAD_HEIGHT", "1280")),
        "fps": int(os.getenv("RK3576_ROAD_FPS", "30")),
      },
      {
        "msg": "wideRoadCameraState",
        "stream": "wide_road",
        "device": os.getenv("RK3576_WIDE_CAM", "/dev/video1"),
        "id": "wide_camera",
        "sensor": os.getenv("RK3576_WIDE_SENSOR", "OX03C10"),
        "mipi_lanes": int(os.getenv("RK3576_WIDE_MIPI_LANES", "4")),
        "dphy": int(os.getenv("RK3576_WIDE_DPHY", "1")),
        "lens_focal_mm": float(os.getenv("RK3576_WIDE_FOCAL_MM", "8.0")),
        "width": int(os.getenv("RK3576_WIDE_WIDTH", "1920")),
        "height": int(os.getenv("RK3576_WIDE_HEIGHT", "1280")),
        "fps": int(os.getenv("RK3576_WIDE_FPS", "30")),
      },
      {
        "msg": "stereoCameraState",
        "stream": "stereo",
        "device": os.getenv("RK3576_STEREO_LEFT_CAM", "/dev/video22"),
        "id": "stereo_left_camera",
        "sensor": os.getenv("RK3576_STEREO_SENSOR", "GC4653"),
        "mipi_lanes": int(os.getenv("RK3576_STEREO_LANES", "4")),
        "dphy": int(os.getenv("RK3576_STEREO_DPHY", "2")),
        "baseline_mm": float(os.getenv("RK3576_STEREO_BASELINE_MM", "160")),  # 160mm baseline
        "lens_focal_mm": float(os.getenv("RK3576_STEREO_FOCAL_MM", "3.6")),
        "width": int(os.getenv("RK3576_STEREO_WIDTH", "2560")),
        "height": int(os.getenv("RK3576_STEREO_HEIGHT", "1440")),
        "fps": int(os.getenv("RK3576_STEREO_FPS", "30")),
        "sync_mode": "master",
      },
      {
        "msg": "stereoCameraStateRight",
        "stream": "stereo_right",
        "device": os.getenv("RK3576_STEREO_RIGHT_CAM", "/dev/video31"),
        "id": "stereo_right_camera",
        "sensor": os.getenv("RK3576_STEREO_SENSOR", "GC4653"),
        "mipi_lanes": int(os.getenv("RK3576_STEREO_LANES", "4")),
        "dphy": int(os.getenv("RK3576_STEREO_DPHY_RIGHT", "2")),
        "baseline_mm": float(os.getenv("RK3576_STEREO_BASELINE_MM", "160")),  # 160mm baseline
        "lens_focal_mm": float(os.getenv("RK3576_STEREO_FOCAL_MM", "3.6")),
        "width": int(os.getenv("RK3576_STEREO_WIDTH", "2560")),
        "height": int(os.getenv("RK3576_STEREO_HEIGHT", "1440")),
        "fps": int(os.getenv("RK3576_STEREO_FPS", "30")),
        "sync_mode": "slave",
      },
      # NEW: Telephoto camera for long-range detection (150-300m)
      {
        "msg": "telephotoCameraState",
        "stream": "telephoto",
        "device": os.getenv("RK3576_TELE_CAM", "/dev/video4"),
        "id": "telephoto_camera",
        "sensor": os.getenv("RK3576_TELE_SENSOR", "OX03C10"),
        "mipi_lanes": int(os.getenv("RK3576_TELE_MIPI_LANES", "4")),
        "dphy": int(os.getenv("RK3576_TELE_DPHY", "3")),
        "lens_focal_mm": float(os.getenv("RK3576_TELE_FOCAL_MM", "16.0")),  # 16mm telephoto
        "width": int(os.getenv("RK3576_TELE_WIDTH", "1920")),
        "height": int(os.getenv("RK3576_TELE_HEIGHT", "1280")),
        "fps": int(os.getenv("RK3576_TELE_FPS", "30")),
        "fov_deg": 20.0,  # Narrow FOV for long-range
      },
    ]
    self._backlight_base: Path | None = None
    self._backlight_max: int | None = None
    self._touch_env_configured = False

    # PWM fan control state
    self._pwm_chip = int(os.getenv("RK3576_FAN_PWM_CHIP", "0"))
    self._pwm_channel = int(os.getenv("RK3576_FAN_PWM_CHANNEL", "0"))
    self._pwm_period_ns = 25000  # 40 kHz
    self._pwm_initialized = False
    self._last_fan_speed = -1

  def get_os_version(self):
    return None

  def get_device_type(self):
    return "rk3576"

  def get_calibration_pitch_limits(self) -> tuple[float, float]:
    """Pitch limits for telephoto long-range detection."""
    return (-0.143101, 0.22235988)

  def get_preferred_display_resolution(self) -> tuple[int, int] | None:
    """RK3576 platforms use 9.3-inch 1600x600 displays (ultrawide)."""
    return (1600, 600)

  def reboot(self, reason=None):
    """Reboot the RK3576 device."""
    _cloudlog().info(f"Initiating reboot (reason: {reason})")
    try:
      subprocess.run(["sudo", "reboot"], check=False)
    except Exception as e:
      _cloudlog().error(f"Reboot failed: {e}")

  def uninstall(self):
    print("uninstall")

  def get_imei(self, slot):
    return f"{random.randint(0, 1 << 32):015d}"

  def get_serial(self):
    return f"rk3576_{self.device_variant.lower().replace('-', '_')}"

  def get_network_info(self):
    return None

  def get_network_type(self):
    return NetworkType.wifi

  def get_sim_info(self):
    return {'sim_id': '', 'mcc_mnc': None, 'network_type': ["Unknown"], 'sim_state': ["ABSENT"], 'data_connected': False}

  def get_sim_lpa(self) -> LPABase:
    raise NotImplementedError("SIM LPA not implemented for RK3576")

  def get_network_strength(self, network_type):
    return NetworkStrength.unknown

  def get_current_power_draw(self):
    """Estimate total system power draw.
    
    RK3576 typical ranges: idle ~4W, active ~10-15W, peak ~20W.
    """
    try:
      active_cores = 0
      for i in range(8):
        freq_path = f'/sys/devices/system/cpu/cpu{i}/cpufreq/scaling_cur_freq'
        try:
          with open(freq_path) as f:
            freq_khz = int(f.read().strip())
            if freq_khz > 600000:
              active_cores += 1
        except (OSError, ValueError):
          pass
      # Rough estimation: 2.5W base + 1.3W per active core
      return 2.5 + active_cores * 1.3
    except Exception:
      return 10.0

  def get_som_power_draw(self):
    """Estimate SoM power draw."""
    return self.get_current_power_draw() * 0.8

  def shutdown(self):
    """Shutdown the RK3576 device."""
    _cloudlog().info("Initiating system shutdown")
    try:
      subprocess.run(["sudo", "shutdown", "-h", "now"], check=False)
    except Exception as e:
      _cloudlog().error(f"Shutdown failed: {e}")

  def set_screen_brightness(self, percentage):
    info = self._resolve_backlight()
    if info is None:
      return

    brightness_path, max_value = info
    try:
      pct = max(0, min(int(percentage), 100))
    except (TypeError, ValueError):
      pct = 0

    target = round((pct / 100.0) * max_value)
    try:
      with brightness_path.open("w") as f:
        f.write(f"{target}\n")
    except OSError as e:
      _cloudlog().warning(f"Failed to write screen brightness: {e}")

  def get_screen_brightness(self):
    info = self._resolve_backlight()
    if info is None:
      return 0

    brightness_path, max_value = info
    try:
      current = int(brightness_path.read_text().strip())
      return max(0, min(100, round((current / max_value) * 100)))
    except (OSError, ValueError) as e:
      _cloudlog().warning(f"Failed to read screen brightness: {e}")
      return 0

  def set_power_save(self, powersave_enabled):
    """Set RK3576 power mode."""
    governor = "powersave" if powersave_enabled else "performance"
    cpu_paths = list(Path("/sys/devices/system/cpu/").glob("cpu[0-7]/cpufreq/scaling_governor"))

    for gov_path in cpu_paths:
      try:
        gov_path.write_text(governor)
      except OSError as e:
        _cloudlog().debug(f"Failed to set CPU governor on {gov_path}: {e}")

    # GPU governor: Mali-G52
    gpu_gov_path = Path(self.GPU_GOV_PATH)
    gpu_governor = "simple_ondemand" if powersave_enabled else "performance"
    try:
      if gpu_gov_path.exists():
        gpu_gov_path.write_text(gpu_governor)
    except OSError as e:
      _cloudlog().debug(f"Failed to set GPU governor: {e}")

    _cloudlog().debug(f"Power mode: {'powersave' if powersave_enabled else 'performance'}")

  def get_gpu_usage_percent(self):
    return 0

  def get_modem_temperatures(self):
    return []

  def set_fan_power(self, percentage: float) -> bool:
    """Set PWM fan speed."""
    try:
      percentage = max(0.0, min(100.0, percentage))

      if percentage == self._last_fan_speed:
        return True

      pwm_base = Path(f"/sys/class/pwm/pwmchip{self._pwm_chip}")
      pwm_path = pwm_base / f"pwm{self._pwm_channel}"

      if not self._pwm_initialized:
        if not pwm_path.exists():
          try:
            (pwm_base / "export").write_text(str(self._pwm_channel))
            import time
            time.sleep(0.1)
          except Exception:
            pass

        if pwm_path.exists():
          (pwm_path / "period").write_text(str(self._pwm_period_ns))
          self._pwm_initialized = True
        else:
          _cloudlog().warning(f"PWM channel {self._pwm_channel} not available")
          return False

      if not pwm_path.exists():
        return False

      duty_cycle_ns = int(self._pwm_period_ns * percentage / 100.0)
      (pwm_path / "duty_cycle").write_text(str(duty_cycle_ns))

      enable_path = pwm_path / "enable"
      current_enable = enable_path.read_text().strip()

      if percentage > 0 and current_enable != "1":
        enable_path.write_text("1")
      elif percentage == 0 and current_enable != "0":
        enable_path.write_text("0")

      self._last_fan_speed = percentage
      return True

    except Exception as e:
      _cloudlog().warning(f"Failed to set fan power: {e}")
      return False

  def get_thermal_config(self):
    """Get RK3576 thermal configuration."""
    from openpilot.system.hardware.base import ThermalConfig, ThermalZone

    # RK3576 thermal zones (similar to RK3588 but may differ)
    cpu_zone_names = ["soc-thermal", "cpu-thermal", "bigcore-thermal"]
    cpu_zones = []
    for name in cpu_zone_names:
      if self._thermal_zone_exists(name):
        cpu_zones.append(ThermalZone(name, scale=1000.0))
    if not cpu_zones:
      cpu_zones = [ThermalZone("soc-thermal", scale=1000.0)]

    # GPU thermal (Mali-G52)
    gpu_zone_names = ["gpu-thermal", "gpu"]
    gpu_zones = []
    for name in gpu_zone_names:
      if self._thermal_zone_exists(name):
        gpu_zones.append(ThermalZone(name, scale=1000.0))

    # NPU thermal
    npu_zone = None
    npu_zone_names = ["npu-thermal", "npu"]
    for name in npu_zone_names:
      if self._thermal_zone_exists(name):
        npu_zone = ThermalZone(name, scale=1000.0)
        break

    return ThermalConfig(
      cpu=cpu_zones if cpu_zones else None,
      gpu=gpu_zones if gpu_zones else None,
      pmic=None,
      memory=None,
      dsp=npu_zone,
    )

  def _thermal_zone_exists(self, zone_name: str) -> bool:
    """Check if thermal zone exists."""
    try:
      for zone_dir in os.listdir("/sys/devices/virtual/thermal"):
        if not zone_dir.startswith("thermal_zone"):
          continue
        type_path = f"/sys/devices/virtual/thermal/{zone_dir}/type"
        if os.path.exists(type_path):
          with open(type_path) as f:
            if f.read().strip() == zone_name:
              return True
      return False
    except Exception:
      return False

  def _detect_rk3576_variant(self) -> str:
    """Detect specific RK3576 variant."""
    try:
      compatible_path = Path('/proc/device-tree/compatible')
      if compatible_path.exists():
        compatible = compatible_path.read_text().strip()

        if 'rk3576' in compatible:
          if 'premium' in compatible or 'pro' in compatible:
            return 'RK3576-Premium'
          return 'RK3576-Generic'

      cpuinfo_path = Path('/proc/cpuinfo')
      if cpuinfo_path.exists():
        cpu_info = cpuinfo_path.read_text()
        if 'rk3576' in cpu_info.lower():
          return 'RK3576-Unknown'

      return 'Unknown'

    except Exception as e:
      _cloudlog().warning(f"RK3576 variant detection failed: {e!r}")
      return 'Unknown'

  def _resolve_backlight(self):
    if self._backlight_base is None or self._backlight_max in (None, 0):
      base = Path("/sys/class/backlight")
      try:
        for entry in sorted(base.iterdir()):
          brightness = entry / "brightness"
          max_brightness = entry / "max_brightness"
          if brightness.exists() and max_brightness.exists():
            try:
              max_value = int(max_brightness.read_text().strip())
            except (OSError, ValueError):
              continue
            self._backlight_base = entry
            self._backlight_max = max_value
            break
      except FileNotFoundError:
        return None

    if self._backlight_base is None or self._backlight_max in (None, 0):
      return None
    return self._backlight_base / "brightness", self._backlight_max

  def _probe_hardware_capabilities(self) -> dict:
    """Probe available hardware capabilities."""
    capabilities = {
      'npu_available': False,
      'gpu_available': False,
      'isp_available': False,
      'vpu_available': False,
      'cpu_cores': {'a53': 4, 'a72': 4},  # RK3576 uses A72 (not A76)
      'memory_gb': self._detect_memory_size(),
      'pcie_available': True,  # RK3576 has PCIe
      # WiFi: AP6275P on-board (RPDZKJ RongPin demo board) — Broadcom BCM4362, WiFi 6 (802.11ax), SDIO
      'telephoto_available': True,  # Premium feature
    }

    # Check NPU availability (same as RK3588)
    npu_paths = [Path('/sys/class/devfreq/fdab0000.npu'), Path('/dev/rknpu')]
    capabilities['npu_available'] = any(p.exists() for p in npu_paths)

    # Check GPU (Mali-G52 - different path from RK3588's Mali-G610)
    gpu_paths = [Path('/sys/class/devfreq/ffc30000.gpu'), Path('/dev/mali0')]
    capabilities['gpu_available'] = any(p.exists() for p in gpu_paths)

    # Check ISP
    isp_paths = [Path('/dev/video0'), Path('/sys/class/video4linux')]
    capabilities['isp_available'] = any(p.exists() for p in isp_paths)

    # Check VPU
    vpu_paths = [Path('/dev/mpp_service'), Path('/sys/class/devfreq/fdb50000.vpu')]
    capabilities['vpu_available'] = any(p.exists() for p in vpu_paths)

    return capabilities

  def _detect_memory_size(self) -> float:
    """Detect actual memory size."""
    try:
      meminfo_path = Path('/proc/meminfo')
      if meminfo_path.exists():
        with open(meminfo_path) as f:
          for line in f:
            if line.startswith('MemTotal:'):
              mem_kb = int(line.split()[1])
              mem_gb = round(mem_kb / (1024 * 1024), 1)
              return mem_gb
      return 4.0
    except Exception:
      return 4.0

  def get_camera_configs(self) -> list[dict[str, str]]:
    env_config = os.getenv("RK3576_CAMERA_CONFIG")
    if env_config:
      configs: list[dict[str, str]] = []
      for entry in env_config.split(';'):
        parts = [p.strip() for p in entry.split(',')]
        if len(parts) >= 4:
          configs.append({"msg": parts[0], "stream": parts[1], "device": parts[2], "id": parts[3]})
      if configs:
        return configs
    return self._camera_defaults

  def set_gps_power(self, enabled: bool) -> None:
    print(f"GPS power control -> {'ON' if enabled else 'OFF'} (no-op on RK3576)")

  def get_sensor_i2c_bus(self) -> int:
    return self._sensor_i2c_bus

  def get_networks(self):
    return None

  def get_camera_config(self):
    """RK3576 5-camera configuration including telephoto."""
    config = {}
    for cam in self.get_camera_configs():
      if cam['id'] == 'road_camera':
        config['road_camera'] = {
          'device_path': cam['device'],
          'sensor': cam.get('sensor', 'OX03C10'),
          'i2c_addr': 0x6C,
          'mipi_lanes': cam.get('mipi_lanes', 4),
          'lens_focal_mm': cam.get('lens_focal_mm', 8.0),
        }
      elif cam['id'] == 'wide_camera':
        config['wide_camera'] = {
          'device_path': cam['device'],
          'sensor': cam.get('sensor', 'OX03C10'),
          'i2c_addr': 0x20,
          'mipi_lanes': cam.get('mipi_lanes', 4),
          'lens_focal_mm': cam.get('lens_focal_mm', 8.0),
        }
      elif cam['id'] == 'stereo_left_camera':
        config['stereo_left'] = {
          'device_path': cam['device'],
          'sensor': cam.get('sensor', 'OX03C10'),
          'mipi_lanes': cam.get('mipi_lanes', 4),
          'baseline_mm': cam.get('baseline_mm', 160.0),  # 160mm (2x RK3588)
          'lens_focal_mm': cam.get('lens_focal_mm', 8.0),
          'sync_mode': 'master',
        }
      elif cam['id'] == 'stereo_right_camera':
        config['stereo_right'] = {
          'device_path': cam['device'],
          'sensor': cam.get('sensor', 'OX03C10'),
          'mipi_lanes': cam.get('mipi_lanes', 4),
          'baseline_mm': cam.get('baseline_mm', 160.0),  # 160mm
          'lens_focal_mm': cam.get('lens_focal_mm', 8.0),
          'sync_mode': 'slave',
        }
      elif cam['id'] == 'telephoto_camera':
        config['telephoto'] = {
          'device_path': cam['device'],
          'sensor': cam.get('sensor', 'OX03C10'),
          'mipi_lanes': cam.get('mipi_lanes', 4),
          'lens_focal_mm': cam.get('lens_focal_mm', 16.0),  # Telephoto
          'fov_deg': cam.get('fov_deg', 20.0),
        }
    return config

  @staticmethod
  def detect() -> bool:
    """Detect if RK3576 hardware is present."""
    try:
      with open('/proc/device-tree/compatible') as f:
        compatible = f.read()
        return 'rk3576' in compatible.lower()
    except OSError:
      return False

  def get_capabilities(self) -> set:
    """Get set of supported hardware capabilities."""
    from openpilot.system.hardware.base import HardwareCapability

    caps = {
      HardwareCapability.GPIO,
      HardwareCapability.CAMERA_MIPI,
      HardwareCapability.V4L2,
      HardwareCapability.NPU,
      HardwareCapability.RGA,
    }
    
    if self.hardware_capabilities.get('gpu_available'):
      caps.add(HardwareCapability.GPU)
    if self.hardware_capabilities.get('pcie_available'):
      caps.add(HardwareCapability.PCIE)
    
    return caps

  def get_can_interfaces(self) -> list[str]:
    interfaces: list[str] = []
    try:
      result = subprocess.run(['ip', 'link', 'show', 'type', 'can'], capture_output=True, text=True, check=True)
      for line in result.stdout.splitlines():
        if ':' in line:
          name = line.split(':', 2)[1].strip()
          if name.startswith('can'):
            interfaces.append(name)
    except subprocess.CalledProcessError:
      pass

    if not interfaces:
      for hint in self._can_interface_hints:
        if os.path.exists(f'/sys/class/net/{hint}'):
          interfaces.append(hint)

    return sorted(set(interfaces))

  def configure_can_interface(self, interface: str, bitrate: int, fd: bool = False) -> bool:
    commands = [
      ['ip', 'link', 'set', interface, 'down'],
      ['ip', 'link', 'set', interface, 'type', 'can', 'bitrate', str(bitrate), 'fd', 'on' if fd else 'off'],
      ['ip', 'link', 'set', interface, 'up'],
    ]
    success = True
    for cmd in commands:
      try:
        subprocess.run(cmd, check=True, capture_output=True)
      except subprocess.CalledProcessError:
        success = False
        break
    return success

  # ============================================================================
  # Stereo Configuration (RK3576 Premium)
  # ============================================================================

  def get_stereo_baseline_mm(self) -> float:
    """Get stereo camera baseline in millimeters.
    
    RK3576 uses 160mm baseline for extended depth perception (0-160m range).
    2x wider than RK3588 for better depth accuracy.
    
    Returns:
      Stereo baseline distance between left and right cameras (160mm)
    """
    return 160.0

  def get_max_reliable_depth_m(self) -> float:
    """Get maximum reliable depth detection distance.
    
    Based on stereo baseline and sensor resolution.
    RK3576 with 160mm baseline: reliable to ~160m (2x RK3588's 80m)
    
    Returns:
      Maximum reliable depth in meters
    """
    return 160.0

  def get_stereo_focal_length_mm(self) -> float:
    """Get stereo camera focal length.
    
    Returns:
      Focal length in millimeters (3.6mm for RK3576 stereo)
    """
    return 3.6
