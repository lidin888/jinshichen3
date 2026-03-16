"""
OX03C10 Camera Sensor Driver

Driver for OX03C10 3MP automotive image sensor.
Used in all 5 cameras on RK3576 Premium platform.

Specifications:
- Resolution: 1920x1280 (3MP)
- Pixel Size: 3.0µm
- Optical Format: 1/2.44"
- Output: 12-bit RAW, NV12
"""

import time
from typing import Dict, Optional, Tuple


class OX03C10Driver:
    """
    OX03C10 Image Sensor Driver
    
    Supports both 8mm (120° FOV) and 16mm (20° FOV) lens configurations.
    """
    
    # Sensor I2C address
    I2C_ADDR = 0x36
    
    # Register addresses (simplified)
    REG_CHIP_ID = 0x300A
    REG_RESET = 0x0103
    REG_MODE_SELECT = 0x0100
    
    # Supported resolutions
    RESOLUTIONS = {
        '1920x1280': (1920, 1280),
        '1920x1080': (1920, 1080),
        '1280x720': (1280, 720),
    }
    
    # Supported frame rates
    FRAME_RATES = [30, 25, 20, 15]
    
    # Lens configurations
    LENS_CONFIGS = {
        '8mm': {
            'focal_length': 8.0,
            'fov_horizontal': 120.0,
            'fov_vertical': 80.0,
        },
        '16mm': {
            'focal_length': 16.0,
            'fov_horizontal': 20.0,
            'fov_vertical': 15.0,
        }
    }
    
    def __init__(self, i2c_bus: int = 0, lens_type: str = '8mm'):
        self.i2c_bus = i2c_bus
        self.lens_type = lens_type
        self.chip_id = None
        self.initialized = False
        
    def detect(self) -> bool:
        """Detect sensor on I2C bus."""
        try:
            # Read chip ID
            chip_id = self._read_register(self.REG_CHIP_ID)
            if chip_id == 0x0353:  # OX03C10 chip ID
                self.chip_id = chip_id
                return True
        except:
            pass
        return False
    
    def initialize(self, resolution: str = '1920x1280', fps: int = 30):
        """Initialize sensor with configuration."""
        if not self.detect():
            raise RuntimeError("OX03C10 not detected")
        
        # Software reset
        self._write_register(self.REG_RESET, 0x01)
        time.sleep(0.01)
        
        # Configure resolution
        self._configure_resolution(resolution)
        
        # Configure frame rate
        self._configure_fps(fps)
        
        # Enable streaming
        self._write_register(self.REG_MODE_SELECT, 0x01)
        
        self.initialized = True
    
    def start_streaming(self):
        """Start video streaming."""
        self._write_register(self.REG_MODE_SELECT, 0x01)
    
    def stop_streaming(self):
        """Stop video streaming."""
        self._write_register(self.REG_MODE_SELECT, 0x00)
    
    def set_exposure(self, exposure_us: int):
        """Set exposure time in microseconds."""
        # Exposure control registers
        pass  # Implementation depends on register map
    
    def set_gain(self, gain_db: float):
        """Set analog gain in dB."""
        # Gain control registers
        pass
    
    def set_white_balance(self, r_gain: float, g_gain: float, b_gain: float):
        """Set white balance gains."""
        # AWB control registers
        pass
    
    def enable_hdr(self, enable: bool):
        """Enable HDR mode."""
        # HDR control registers
        pass
    
    def get_lens_config(self) -> Dict:
        """Get lens configuration."""
        return self.LENS_CONFIGS.get(self.lens_type, self.LENS_CONFIGS['8mm'])
    
    def get_camera_matrix(self) -> Optional[Dict]:
        """
        Get camera intrinsic matrix.
        
        Returns:
            Dictionary with fx, fy, cx, cy
        """
        lens = self.get_lens_config()
        width, height = self.RESOLUTIONS['1920x1280']
        
        # Calculate focal length in pixels
        fov_rad = lens['fov_horizontal'] * 3.14159 / 180.0
        fx = (width / 2) / (fov_rad / 2)
        fy = fx  # Square pixels
        
        cx = width / 2
        cy = height / 2
        
        return {
            'fx': fx,
            'fy': fy,
            'cx': cx,
            'cy': cy,
            'fov_h': lens['fov_horizontal'],
            'fov_v': lens['fov_vertical'],
        }
    
    def _read_register(self, reg: int) -> int:
        """Read I2C register."""
        import smbus2
        bus = smbus2.SMBus(self.i2c_bus)
        try:
            # 16-bit register address
            bus.write_byte_data(self.I2C_ADDR, (reg >> 8) & 0xFF, reg & 0xFF)
            return bus.read_byte(self.I2C_ADDR)
        finally:
            bus.close()
    
    def _write_register(self, reg: int, value: int):
        """Write I2C register."""
        import smbus2
        bus = smbus2.SMBus(self.i2c_bus)
        try:
            bus.write_word_data(self.I2C_ADDR, reg, value)
        finally:
            bus.close()
    
    def _configure_resolution(self, resolution: str):
        """Configure sensor resolution."""
        if resolution not in self.RESOLUTIONS:
            raise ValueError(f"Unsupported resolution: {resolution}")
        
        # Resolution configuration registers
        # This is sensor-specific
        pass
    
    def _configure_fps(self, fps: int):
        """Configure frame rate."""
        if fps not in self.FRAME_RATES:
            raise ValueError(f"Unsupported FPS: {fps}")
        
        # Frame rate configuration registers
        pass
