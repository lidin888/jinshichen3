from __future__ import annotations

from typing import Any

# Delegate core management to hardware layer
from openpilot.common.hardware.rk3588.core import get_core_manager


class RK3588PlatformConfig:
  """RK3588 platform configuration - high level hardware specs."""

  name = "rk3588"

  # Core management
  def big_core_pool(self) -> str:
    return get_core_manager().get_pool("BIG_CORE_POOL", default="4-7")

  def little_core_pool(self) -> str:
    return get_core_manager().get_pool("LITTLE_CORE_POOL", default="0-3")

  def uploader_core_pool(self) -> str:
    return get_core_manager().get_pool("UPLOADER_CORE_POOL", default="0")

  def loggerd_core_pool(self) -> str:
    return get_core_manager().get_pool("LOGGERD_CORE_POOL", default="1")

  def encoderd_core_pool(self) -> str:
    return get_core_manager().get_pool("ENCODER_CORE_POOL", default="3")

  def camerad_core_pool(self) -> str:
    return get_core_manager().get_pool("CAMERAD_CORE_POOL", default="2")

  # Audio defaults
  class audio:
    # Sink hints for MAX98357/I2S0-style devices
    default_sink_hints = (
      "i2s",
      "i2s0",
      "i2s-hifi",
      "i2s0-8ch",
      "max983",
      "max98357",
      "rk3588",
      "audio-i2s",
      "simple-audio-card",
      "rk809",
    )

    # No microphone on this board
    default_capture_hint = None

  # Camera defaults (device nodes)
  class cameras:
    road = "/dev/video0"
    driver = "/dev/video4"
    wide = "/dev/video1"
    stereo_left = "/dev/video22"
    stereo_right = "/dev/video31"

  # Vision models - specific to RKNN/RK3588
  class models:
    vision_rknn = "driving_vision.rknn"
    policy_rknn = "driving_policy.rknn"
    road_seg_rknn = "pp_liteseg_rk3588.rknn"
    road_seg_axcl = "pp_liteseg_ax650n.axmodel"

  # Platform ID
  dongle_prefix = "rk3588"

  def as_dict(self) -> dict[str, Any]:
    return {
      "name": self.name,
      "audio": {
        "sink_hints": list(self.audio.default_sink_hints),
        "capture_hint": self.audio.default_capture_hint,
      },
      "cameras": {
        "road": self.cameras.road,
        "driver": self.cameras.driver,
        "wide": self.cameras.wide,
        "stereo": [self.cameras.stereo_left, self.cameras.stereo_right],
      },
      "core_pools": {
        "big": self.big_core_pool(),
        "little": self.little_core_pool(),
        "uploader": self.uploader_core_pool(),
        "loggerd": self.loggerd_core_pool(),
        "encoderd": self.encoderd_core_pool(),
        "camerad": self.camerad_core_pool(),
      },
      "dongle_prefix": self.dongle_prefix,
    }


_config_instance: RK3588PlatformConfig | None = None


def get_rk3588_config() -> RK3588PlatformConfig:
  """Get singleton platform config instance."""
  global _config_instance
  if _config_instance is None:
    _config_instance = RK3588PlatformConfig()
  return _config_instance
