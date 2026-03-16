"""
RK3576 GPIO Controller

GPIO management for RK3576 including camera power sequencing,
fan control, and display management.
"""

import os
import time
from pathlib import Path
from typing import Optional


class RK3576GPIO:
    """
    RK3576 GPIO Controller
    
    Manages GPIO pins for:
    - Camera power/reset sequencing
    - Fan PWM control
    - Display backlight
    - LED indicators
    """
    
    GPIO_BASE_PATH = Path('/sys/class/gpio')
    PWM_BASE_PATH = Path('/sys/class/pwm')
    
    def __init__(self):
        self.initialized = False
        self._exported_gpios = set()
        self._fan_pwm_chip = 15  # PWM15 for fan
        
    def initialize(self):
        """Initialize GPIO subsystem."""
        if not self.GPIO_BASE_PATH.exists():
            raise RuntimeError("GPIO subsystem not available")
        
        # Export required GPIOs
        self._export_gpio('3C7')  # LED Power
        self._export_gpio('3C6')  # LED Status
        self._export_gpio('4A7')  # Fan PWM
        self._export_gpio('4A6')  # Fan Tach
        
        # Setup camera GPIOs
        for i in range(4):  # CSI0-3
            self._setup_camera_gpio(i)
        
        self.initialized = True
    
    def _export_gpio(self, gpio_num: str):
        """Export a GPIO pin."""
        try:
            export_file = self.GPIO_BASE_PATH / 'export'
            if export_file.exists():
                export_file.write_text(gpio_num)
                self._exported_gpios.add(gpio_num)
        except:
            pass
    
    def _setup_camera_gpio(self, csi_id: int):
        """Setup GPIOs for CSI interface."""
        # GPIO pins for each CSI (RST, PWDN)
        csi_gpios = {
            0: ('1B0', '1B1'),  # CSI0
            1: ('1B4', '1B5'),  # CSI1
            2: ('2C0', '2C1'),  # CSI2
            3: ('2C4', '2C5'),  # CSI3
        }
        
        if csi_id in csi_gpios:
            rst, pwdn = csi_gpios[csi_id]
            self._export_gpio(rst)
            self._export_gpio(pwdn)
    
    def camera_power_on(self, camera_id: int):
        """Power on specific camera."""
        # Set power-down pin low (active low)
        pwdn_pin = self._get_camera_pwdn_pin(camera_id)
        if pwdn_pin:
            self._write_gpio(pwdn_pin, 0)
            time.sleep(0.01)
        
        # Release reset (active low)
        rst_pin = self._get_camera_rst_pin(camera_id)
        if rst_pin:
            self._write_gpio(rst_pin, 1)
    
    def camera_power_off(self, camera_id: int):
        """Power off specific camera."""
        pwdn_pin = self._get_camera_pwdn_pin(camera_id)
        if pwdn_pin:
            self._write_gpio(pwdn_pin, 1)
    
    def camera_reset(self, camera_id: int):
        """Reset specific camera."""
        rst_pin = self._get_camera_rst_pin(camera_id)
        if rst_pin:
            self._write_gpio(rst_pin, 0)
            time.sleep(0.01)
            self._write_gpio(rst_pin, 1)
    
    def _get_camera_pwdn_pin(self, camera_id: int) -> Optional[str]:
        """Get power-down GPIO for camera."""
        pwdn_pins = {0: '1B1', 1: '1B5', 2: '2C1', 3: '2C1', 4: '2C5'}
        return pwdn_pins.get(camera_id)
    
    def _get_camera_rst_pin(self, camera_id: int) -> Optional[str]:
        """Get reset GPIO for camera."""
        rst_pins = {0: '1B0', 1: '1B4', 2: '2C0', 3: '2C0', 4: '2C4'}
        return rst_pins.get(camera_id)
    
    def _write_gpio(self, gpio_num: str, value: int):
        """Write value to GPIO."""
        try:
            gpio_path = self.GPIO_BASE_PATH / f'gpio{gpio_num}' / 'value'
            if gpio_path.exists():
                gpio_path.write_text(str(value))
        except:
            pass
    
    def set_fan_speed(self, percent: int):
        """Set fan speed (0-100%)."""
        percent = max(0, min(100, percent))
        
        # Convert to PWM duty cycle (0-255)
        duty = int(percent * 255 / 100)
        
        try:
            pwm_path = self.PWM_BASE_PATH / f'pwmchip{self._fan_pwm_chip}' / 'pwm0'
            if pwm_path.exists():
                # Set duty cycle
                (pwm_path / 'duty_cycle').write_text(str(duty))
        except:
            pass
    
    def get_fan_speed(self) -> int:
        """Get current fan speed percentage."""
        try:
            pwm_path = self.PWM_BASE_PATH / f'pwmchip{self._fan_pwm_chip}' / 'pwm0' / 'duty_cycle'
            if pwm_path.exists():
                duty = int(pwm_path.read_text())
                return int(duty * 100 / 255)
        except:
            pass
        return 0
    
    def set_led(self, led: str, state: bool):
        """Set LED state (power, status, error)."""
        led_pins = {
            'power': '3C7',
            'status': '3C6',
            'error': '3C5',
        }
        
        if led in led_pins:
            self._write_gpio(led_pins[led], 1 if state else 0)
    
    def set_display_backlight(self, percent: int):
        """Set display backlight brightness."""
        percent = max(0, min(100, percent))
        
        try:
            bl_path = Path('/sys/class/backlight/dsi-backlight/brightness')
            if bl_path.exists():
                max_brightness = int(Path('/sys/class/backlight/dsi-backlight/max_brightness').read_text())
                brightness = int(percent * max_brightness / 100)
                bl_path.write_text(str(brightness))
        except:
            pass
    
    def cleanup(self):
        """Cleanup GPIO resources."""
        # Turn off all cameras
        for i in range(5):
            self.camera_power_off(i)
        
        # Turn off LEDs
        self.set_led('power', False)
        self.set_led('status', False)
        
        # Unexport GPIOs
        for gpio in self._exported_gpios:
            try:
                unexport = self.GPIO_BASE_PATH / 'unexport'
                unexport.write_text(gpio)
            except:
                pass
