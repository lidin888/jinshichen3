"""RK3588 performance policies for thermal/power management."""

from dataclasses import dataclass
from enum import Enum


class PerformanceMode(Enum):
    """Performance modes for RK3588."""
    MAX_PERFORMANCE = "max_performance"     # All cores, max clocks, high power
    BALANCED = "balanced"                   # Default, balanced power/perf
    POWER_SAVE = "power_save"              # Reduce clocks, disable unused cores
    THERMAL_THROTTLE = "thermal_throttle"   # Emergency thermal protection


@dataclass
class PerformancePolicy:
    """Performance policy configuration."""
    mode: PerformanceMode
    max_npu_cores: int              # Limit NPU cores in use
    max_npu_freq_mhz: int           # NPU frequency limit
    max_gpu_freq_mhz: int           # GPU frequency limit
    max_dmc_freq_mhz: int           # DMC (DDR) frequency limit
    npu_governor: str               # NPU frequency governor (userspace, performance)
    thermal_threshold_c: float      # Temperature threshold for throttling


class RK3588PerformancePolicy:
    """Manages performance policies for RK3588."""

    POLICIES = {
        PerformanceMode.MAX_PERFORMANCE: PerformancePolicy(
            mode=PerformanceMode.MAX_PERFORMANCE,
            max_npu_cores=3,
            max_npu_freq_mhz=1000,
            max_gpu_freq_mhz=1000,
            max_dmc_freq_mhz=2112,
            npu_governor="performance",
            thermal_threshold_c=85.0,
        ),

        PerformanceMode.BALANCED: PerformancePolicy(
            mode=PerformanceMode.BALANCED,
            max_npu_cores=3,
            max_npu_freq_mhz=800,
            max_gpu_freq_mhz=800,
            max_dmc_freq_mhz=1560,
            npu_governor="userspace",
            thermal_threshold_c=75.0,
        ),

        PerformanceMode.POWER_SAVE: PerformancePolicy(
            mode=PerformanceMode.POWER_SAVE,
            max_npu_cores=3,  # all 3 cores always needed: modeld=0, SceneSeg=1, policy=2
            max_npu_freq_mhz=600,
            max_gpu_freq_mhz=600,
            max_dmc_freq_mhz=1056,
            npu_governor="userspace",
            thermal_threshold_c=70.0,
        ),
    }

    @classmethod
    def get_policy(cls, mode: PerformanceMode) -> PerformancePolicy:
        """Get performance policy for a mode."""
        return cls.POLICIES[mode]
