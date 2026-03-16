"""
RK3576 NPU Manager

NPU management for RK3576 (same 6 TOPS as RK3588).
3-core NPU with intelligent workload distribution.
"""

import os
import time
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class NPUCoreStatus:
    """Status of a single NPU core."""
    core_id: int
    frequency_mhz: int
    utilization_percent: float
    temperature_c: float
    tasks_queued: int


class RK3576NPU:
    """
    RK3576 NPU Manager
    
    Manages 3-core NPU (6 TOPS total):
    - Core 0: Driving vision + Long-range model
    - Core 1: Scene segmentation (SceneSeg + PP-LiteSeg)
    - Core 2: Policy + YOLO detection
    """
    
    # NPU core assignment (same as RK3588)
    CORE_ALLOCATION = {
        0: {
            'name': 'driving_vision',
            'models': ['driving_vision', 'long_range_vision'],
            'cameras': ['road', 'telephoto'],
            'budget_tops': 2.0,
        },
        1: {
            'name': 'segmentation',
            'models': ['SceneSeg', 'PP-LiteSeg'],
            'cameras': ['stereo_left'],
            'budget_tops': 1.5,
        },
        2: {
            'name': 'detection',
            'models': ['Policy', 'YOLO-road', 'YOLO-stereo_right'],
            'cameras': ['road', 'stereo_right'],
            'budget_tops': 1.3,
        }
    }
    
    def __init__(self):
        self.initialized = False
        self._npu_path = Path('/sys/class/npu')
        self._current_freq = 1000
        self._core_status = {}
        
    def initialize(self):
        """Initialize NPU subsystem."""
        # Set default frequency
        self.set_frequency(1000)
        
        # Initialize core status tracking
        for core_id in range(3):
            self._core_status[core_id] = NPUCoreStatus(
                core_id=core_id,
                frequency_mhz=1000,
                utilization_percent=0.0,
                temperature_c=0.0,
                tasks_queued=0
            )
        
        self.initialized = True
    
    def set_frequency(self, freq_mhz: int):
        """Set NPU frequency."""
        freq_mhz = max(200, min(1000, freq_mhz))
        
        try:
            # RK3576 uses same NPU as RK3588
            freq_path = self._npu_path / 'npu0' / 'clk_freq'
            if freq_path.exists():
                freq_path.write_text(str(freq_mhz))
                self._current_freq = freq_mhz
        except:
            pass
    
    def get_frequency(self) -> int:
        """Get current NPU frequency."""
        try:
            freq_path = self._npu_path / 'npu0' / 'clk_freq'
            if freq_path.exists():
                return int(freq_path.read_text())
        except:
            pass
        return self._current_freq
    
    def get_utilization(self) -> Dict[int, float]:
        """Get utilization for each NPU core."""
        util = {}
        for core_id in range(3):
            try:
                util_path = self._npu_path / f'npu{core_id}' / 'utilization'
                if util_path.exists():
                    util[core_id] = float(util_path.read_text()) / 10.0
                else:
                    util[core_id] = 0.0
            except:
                util[core_id] = 0.0
        return util
    
    def get_core_status(self, core_id: int) -> NPUCoreStatus:
        """Get detailed status of NPU core."""
        util = self.get_utilization()
        
        return NPUCoreStatus(
            core_id=core_id,
            frequency_mhz=self.get_frequency(),
            utilization_percent=util.get(core_id, 0.0),
            temperature_c=self._get_core_temperature(core_id),
            tasks_queued=self._core_status.get(core_id, NPUCoreStatus(0,0,0,0,0)).tasks_queued
        )
    
    def _get_core_temperature(self, core_id: int) -> float:
        """Get temperature of NPU core."""
        try:
            # NPU temperature usually in thermal_zone1 or zone2
            temp_path = Path(f'/sys/class/thermal/thermal_zone{1 + core_id}/temp')
            if temp_path.exists():
                return int(temp_path.read_text()) / 1000.0
        except:
            pass
        return 0.0
    
    def assign_model_to_core(self, model_name: str, core_id: int) -> bool:
        """Assign a model to specific NPU core."""
        if core_id not in self.CORE_ALLOCATION:
            return False
        
        # In real implementation, this would use RKNN API
        # to bind model to specific core
        self.CORE_ALLOCATION[core_id]['models'].append(model_name)
        return True
    
    def get_core_for_model(self, model_name: str) -> int:
        """Get recommended NPU core for model."""
        for core_id, alloc in self.CORE_ALLOCATION.items():
            if model_name in alloc['models']:
                return core_id
        return 0  # Default to core 0
    
    def get_available_tops(self, core_id: int) -> float:
        """Get available TOPS for a core."""
        if core_id not in self.CORE_ALLOCATION:
            return 0.0
        
        budget = self.CORE_ALLOCATION[core_id]['budget_tops']
        util = self.get_utilization().get(core_id, 0.0)
        
        return budget * (1.0 - util / 100.0)
    
    def is_dual_model_supported(self) -> bool:
        """Check if dual-model architecture is supported."""
        return True  # RK3576 supports dual models (standard + long-range)
    
    def get_total_utilization(self) -> float:
        """Get average utilization across all cores."""
        utils = self.get_utilization()
        if not utils:
            return 0.0
        return sum(utils.values()) / len(utils)
    
    def cleanup(self):
        """Cleanup NPU resources."""
        # Reset to default frequency
        self.set_frequency(1000)
        self.initialized = False
