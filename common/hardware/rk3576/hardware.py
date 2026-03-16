"""
RK3576 Hardware Interface

Complete hardware abstraction for RK3576 Premium platform.
Integrates camera, NPU, GPIO, and display subsystems.
"""

import os
import time
from typing import Optional, Dict, List
from pathlib import Path

from openpilot.common.hardware.rk3576.config import RK3576Config
from openpilot.common.hardware.rk3576.pins import RK3576Pins
from openpilot.common.hardware.rk3576.npu import RK3576NPU
from openpilot.common.hardware.rk3576.camera import RK3576CameraHAL
from openpilot.common.hardware.rk3576.gpio import RK3576GPIO


class RK3576Hardware:
    """
    RK3576 Premium Hardware Controller
    
    Manages all hardware resources for the RK3576 platform including:
    - 5-camera array (including telephoto)
    - 3-core NPU scheduling
    - 9.3-inch dual display
    - 160mm stereo depth
    """
    
    def __init__(self):
        self.config = RK3576Config()
        self.pins = RK3576Pins()
        self.npu = RK3576NPU()
        self.camera = RK3576CameraHAL()
        self.gpio = RK3576GPIO()
        
        self.initialized = False
        self._thermal_zones = []
        self._cpu_freq_path = Path('/sys/devices/system/cpu/cpu0/cpufreq')
        
    def initialize(self) -> bool:
        """Initialize all hardware subsystems."""
        try:
            # Initialize GPIO first
            self.gpio.initialize()
            
            # Power on cameras in sequence
            self._power_sequence_cameras()
            
            # Initialize NPU
            self.npu.initialize()
            
            # Initialize camera HAL
            self.camera.initialize()
            
            # Setup thermal monitoring
            self._setup_thermal()
            
            self.initialized = True
            return True
            
        except Exception as e:
            print(f"RK3576 hardware initialization failed: {e}")
            return False
    
    def _power_sequence_cameras(self):
        """Power on cameras in proper sequence."""
        # Order: Road -> Wide -> Stereo -> Telephoto
        power_sequence = ['road', 'wide_road', 'stereo_left', 'stereo_right', 'telephoto']
        
        for cam_name in power_sequence:
            if cam_name in self.config.CAMERAS:
                cam_config = self.config.CAMERAS[cam_name]
                self.gpio.camera_power_on(cam_config['id'])
                time.sleep(0.1)  # Delay between cameras
    
    def _setup_thermal(self):
        """Setup thermal zone monitoring."""
        thermal_path = Path('/sys/class/thermal')
        if thermal_path.exists():
            self._thermal_zones = list(thermal_path.glob('thermal_zone*'))
    
    def get_thermal_status(self) -> Dict[str, float]:
        """Get thermal status of all zones."""
        temps = {}
        for zone in self._thermal_zones:
            try:
                name = (zone / 'type').read_text().strip()
                temp = int((zone / 'temp').read_text()) / 1000.0
                temps[name] = temp
            except:
                continue
        return temps
    
    def get_cpu_temperature(self) -> float:
        """Get CPU temperature."""
        try:
            thermal_file = Path('/sys/class/thermal/thermal_zone0/temp')
            if thermal_file.exists():
                return int(thermal_file.read_text()) / 1000.0
        except:
            pass
        return 0.0
    
    def get_npu_temperature(self) -> float:
        """Get NPU temperature."""
        # NPU typically on thermal_zone1 or zone2
        for zone in self._thermal_zones:
            try:
                name = (zone / 'type').read_text().strip()
                if 'npu' in name.lower():
                    return int((zone / 'temp').read_text()) / 1000.0
            except:
                continue
        return 0.0
    
    def set_fan_speed(self, percent: int):
        """Set cooling fan speed (0-100%)."""
        self.gpio.set_fan_speed(percent)
    
    def get_fan_speed(self) -> int:
        """Get current fan speed percentage."""
        return self.gpio.get_fan_speed()
    
    def is_thermal_throttling(self) -> bool:
        """Check if thermal throttling is active."""
        cpu_temp = self.get_cpu_temperature()
        return cpu_temp > self.config.THERMAL_THROTTLE_TEMP_C
    
    def get_performance_stats(self) -> Dict:
        """Get comprehensive performance statistics."""
        return {
            'cpu_temp_c': self.get_cpu_temperature(),
            'npu_temp_c': self.get_npu_temperature(),
            'thermal_zones': self.get_thermal_status(),
            'fan_speed_pct': self.get_fan_speed(),
            'is_throttling': self.is_thermal_throttling(),
            'npu_utilization': self.npu.get_utilization(),
            'camera_fps': self.camera.get_fps_stats(),
        }
    
    def enter_low_power_mode(self):
        """Enter low power mode for parking/standby."""
        # Reduce NPU frequency
        self.npu.set_frequency(500)  # 500 MHz
        
        # Turn off non-essential cameras
        for cam in ['wide_road', 'telephoto']:
            self.gpio.camera_power_off(self.config.CAMERAS[cam]['id'])
        
        # Reduce fan speed
        self.set_fan_speed(30)
    
    def exit_low_power_mode(self):
        """Exit low power mode."""
        # Restore NPU frequency
        self.npu.set_frequency(1000)  # 1 GHz
        
        # Power on all cameras
        self._power_sequence_cameras()
        
        # Restore fan control
        self.set_fan_speed(50)
    
    def get_platform_info(self) -> Dict:
        """Get platform identification info."""
        return {
            'platform': self.config.PLATFORM_NAME,
            'tier': self.config.PLATFORM_TIER,
            'npu_cores': self.config.NPU_CORES,
            'npu_tops': self.config.NPU_TOPS,
            'cameras': len(self.config.CAMERAS),
            'telephoto_enabled': self.config.is_telephoto_enabled(),
            'stereo_baseline_mm': self.config.STEREO_BASELINE_MM,
        }
    
    def cleanup(self):
        """Cleanup hardware resources."""
        self.camera.cleanup()
        self.npu.cleanup()
        self.gpio.cleanup()
        self.initialized = False
