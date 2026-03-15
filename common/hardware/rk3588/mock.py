from openpilot.common.hardware.rk3588.hardware import RK3588Hardware

class MockRK3588Hardware(RK3588Hardware):
  """Mock implementation of RK3588 hardware for testing/CI."""
  
  def __init__(self):
    # Skip actual hardware initialization
    pass

  @staticmethod
  def detect() -> bool:
    return True

  def initialize_hardware(self):
    print("MockRK3588Hardware: initialization skipped")

  def get_sensors(self) -> list:
    return []

  def get_can_interfaces(self) -> list[str]:
    return []

  def get_can_interface_status(self) -> dict:
    return {}

  def configure_can_interface(self, interface: str, bitrate: int, fd: bool = False) -> bool:
    return True

  def _sync_rtc_time(self):
    pass

  def _optimize_cpu_performance(self):
    pass

  def _optimize_memory_performance(self):
    pass

  def _configure_power_management(self, mode=None):
    pass

  def _configure_cpu_affinity(self):
    pass
