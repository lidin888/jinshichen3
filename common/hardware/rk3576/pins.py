"""
RK3576 Pin Definitions

Pin mappings for RK3576 Premium board.

IMPORTANT: RK3576 pins are DIFFERENT from RK3588!
- GPIO banks: 0-4 (same naming)
- But specific pin assignments differ
- UART1 is on GPIO0 (vs GPIO4 on RK3588)
- Fan PWM is on GPIO0 (vs GPIO4 on RK3588)

5-Camera Configuration:
- CSI0: Road camera, OX03C10, 8mm, 120° FOV
- CSI1: Wide road camera, OX03C10, 1.7mm, 150° FOV
- CSI2: Stereo pair (left/right), GC4653, 3.6mm, 110° FOV, 160mm baseline
- CSI3: Telephoto camera, OX03C10, 16mm, 20° FOV, 150-300m range

Reference: Ubuntu standard GPIO sysfs (/sys/class/gpio/)
"""

from enum import Enum
from typing import Dict, Tuple


class PinType(Enum):
    GPIO = "gpio"
    I2C = "i2c"
    SPI = "spi"
    UART = "uart"
    CAN = "can"
    CSI = "csi"
    DSI = "dsi"
    PWM = "pwm"
    ADC = "adc"


class RK3576Pins:
    """
    RK3576 Pin Definitions
    
    GPIO naming: GPIO{bank}_{group}{idx}
    - bank: 0-4
    - group: A, B, C, D
    - idx: 0-7
    
    GPIO Number calculation: (bank * 32) + (group_index * 8) + idx
    where group_index: A=0, B=1, C=2, D=3
    
    Example: GPIO0_B7 = (0 * 32) + (1 * 8) + 7 = 15
    """
    
    # System Control
    GPIO_POWER_EN = (0, "A", 0, PinType.GPIO)   # GPIO0_A0 = 0
    GPIO_RESET_N = (0, "A", 1, PinType.GPIO)    # GPIO0_A1 = 1
    
    # LED Indicators (on GPIO3 - same as RK3588)
    LED_POWER = (3, "C", 7, PinType.GPIO)       # GPIO3_C7 = 127
    LED_STATUS = (3, "C", 6, PinType.GPIO)      # GPIO3_C6 = 126
    LED_ERROR = (3, "C", 5, PinType.GPIO)       # GPIO3_C5 = 125
    
    # Fan Control (PWM on GPIO0 - DIFFERENT from RK3588's GPIO4!)
    FAN_PWM = (0, "B", 7, PinType.PWM)          # GPIO0_B7 = 15
    FAN_TACH = (0, "C", 0, PinType.GPIO)        # GPIO0_C0 = 16
    
    # CAN Bus (on GPIO2)
    CAN0_TX = (2, "B", 0, PinType.CAN)          # GPIO2_B0
    CAN0_RX = (2, "B", 1, PinType.CAN)          # GPIO2_B1
    CAN0_STB = (2, "B", 2, PinType.GPIO)        # GPIO2_B2
    
    CAN1_TX = (2, "B", 3, PinType.CAN)          # GPIO2_B3
    CAN1_RX = (2, "B", 4, PinType.CAN)          # GPIO2_B4
    CAN1_STB = (2, "B", 5, PinType.GPIO)        # GPIO2_B5
    
    # I2C for Camera/Sensors (on GPIO0 - DIFFERENT from RK3588!)
    I2C3_SCL = (0, "C", 0, PinType.I2C)         # GPIO0_C0 = 16 - Camera control
    I2C3_SDA = (0, "B", 7, PinType.I2C)         # GPIO0_B7 = 15 - Camera control
    
    I2C5_SCL = (0, "B", 6, PinType.I2C)         # GPIO0_B6 = 14 - Display/Touch
    I2C5_SDA = (0, "B", 5, PinType.I2C)         # GPIO0_B5 = 13 - Display/Touch
    
    # SPI (on GPIO1)
    SPI0_CLK = (1, "A", 0, PinType.SPI)         # GPIO1_A0
    SPI0_MOSI = (1, "A", 1, PinType.SPI)        # GPIO1_A1
    SPI0_MISO = (1, "A", 2, PinType.SPI)        # GPIO1_A2
    SPI0_CS0 = (1, "A", 3, PinType.SPI)         # GPIO1_A3
    
    # UART (on GPIO0 - DIFFERENT from RK3588's GPIO4!)
    UART0_TX = (0, "B", 0, PinType.UART)        # GPIO0_B0 - Debug console
    UART0_RX = (0, "B", 1, PinType.UART)        # GPIO0_B1 - Debug console
    
    UART1_TX = (0, "C", 1, PinType.UART)        # GPIO0_C1 - GPS/BT
    UART1_RX = (0, "C", 2, PinType.UART)        # GPIO0_C2 - GPS/BT
    UART1_CTS = (0, "C", 3, PinType.GPIO)       # GPIO0_C3
    UART1_RTS = (0, "C", 4, PinType.GPIO)       # GPIO0_C4
    
    UART3_TX = (3, "A", 4, PinType.UART)        # GPIO3_A4 - Modem
    UART3_RX = (3, "A", 5, PinType.UART)        # GPIO3_A5 - Modem
    
    UART4_TX = (3, "A", 6, PinType.UART)        # GPIO3_A6 - OBD/CAN
    UART4_RX = (3, "A", 7, PinType.UART)        # GPIO3_A7 - OBD/CAN
    
    # CSI Camera Interfaces (5 cameras)
    # CSI0 - Road camera (on GPIO1)
    CSI0_RST = (1, "B", 0, PinType.GPIO)        # GPIO1_B0
    CSI0_PWDN = (1, "B", 1, PinType.GPIO)       # GPIO1_B1
    CSI0_CLK = (1, "B", 2, PinType.GPIO)        # GPIO1_B2
    CSI0_MCLK = (1, "B", 3, PinType.GPIO)       # GPIO1_B3
    
    # CSI1 - Wide road camera (on GPIO1)
    CSI1_RST = (1, "B", 4, PinType.GPIO)        # GPIO1_B4
    CSI1_PWDN = (1, "B", 5, PinType.GPIO)       # GPIO1_B5
    CSI1_CLK = (1, "B", 6, PinType.GPIO)        # GPIO1_B6
    CSI1_MCLK = (1, "B", 7, PinType.GPIO)       # GPIO1_B7
    
    # CSI2 - Stereo pair left/right (on GPIO2)
    CSI2_RST = (2, "C", 0, PinType.GPIO)        # GPIO2_C0
    CSI2_PWDN = (2, "C", 1, PinType.GPIO)       # GPIO2_C1
    CSI2_CLK = (2, "C", 2, PinType.GPIO)        # GPIO2_C2
    CSI2_MCLK = (2, "C", 3, PinType.GPIO)       # GPIO2_C3
    
    # CSI3 - Telephoto camera (on GPIO2)
    CSI3_RST = (2, "C", 4, PinType.GPIO)        # GPIO2_C4
    CSI3_PWDN = (2, "C", 5, PinType.GPIO)       # GPIO2_C5
    CSI3_CLK = (2, "C", 6, PinType.GPIO)        # GPIO2_C6
    CSI3_MCLK = (2, "C", 7, PinType.GPIO)       # GPIO2_C7
    
    # DSI Display Interface (9.3-inch 1600x600) (on GPIO4)
    DSI_RST = (4, "C", 0, PinType.DSI)          # GPIO4_C0
    DSI_PWDN = (4, "C", 1, PinType.DSI)         # GPIO4_C1
    DSI_BL_PWM = (4, "C", 2, PinType.PWM)       # GPIO4_C2 - Backlight PWM
    DSI_TP_RST = (4, "C", 3, PinType.GPIO)      # GPIO4_C3 - Touch reset
    DSI_TP_INT = (4, "C", 4, PinType.GPIO)      # GPIO4_C4 - Touch interrupt
    
    # Power/Thermal (on GPIO0)
    PMIC_INT = (0, "A", 2, PinType.GPIO)        # GPIO0_A2
    TEMP_ALERT = (0, "A", 3, PinType.GPIO)      # GPIO0_A3
    
    # USB (on GPIO3)
    USB_HUB_RST = (3, "B", 0, PinType.GPIO)     # GPIO3_B0
    USB_OTG_VBUS = (3, "B", 1, PinType.GPIO)    # GPIO3_B1
    
    # Storage (on GPIO3)
    SD_CARD_DET = (3, "B", 2, PinType.GPIO)     # GPIO3_B2
    EMMC_RST = (3, "B", 3, PinType.GPIO)        # GPIO3_B3
    
    @classmethod
    def get_gpio_number(cls, bank: int, group: str, idx: int) -> int:
        """
        Calculate Linux GPIO number from bank/group/index.
        
        Formula: gpio_number = (bank * 32) + (group_index * 8) + idx
        where group_index: A=0, B=1, C=2, D=3
        
        Example:
            GPIO0_B7 = (0 * 32) + (1 * 8) + 7 = 15
            GPIO3_C7 = (3 * 32) + (2 * 8) + 7 = 127
        """
        group_map = {'A': 0, 'B': 1, 'C': 2, 'D': 3}
        group_idx = group_map.get(group.upper(), 0)
        return (bank * 32) + (group_idx * 8) + idx
    
    @classmethod
    def get_pin_gpio_number(cls, pin) -> int:
        """Get Linux GPIO number for a pin tuple."""
        bank, group, idx, _ = pin
        return cls.get_gpio_number(bank, group, idx)
    
    @classmethod
    def get_pin_name(cls, pin) -> str:
        """Get formatted pin name."""
        bank, group, idx, ptype = pin
        return f"GPIO{bank}_{group}{idx}"
    
    @classmethod
    def get_camera_pins(cls, camera_id: int) -> Dict[str, Tuple]:
        """Get pin configuration for camera."""
        pin_maps = {
            0: {  # Road
                'rst': cls.CSI0_RST,
                'pwdn': cls.CSI0_PWDN,
                'clk': cls.CSI0_CLK,
                'mclk': cls.CSI0_MCLK,
            },
            1: {  # Wide road
                'rst': cls.CSI1_RST,
                'pwdn': cls.CSI1_PWDN,
                'clk': cls.CSI1_CLK,
                'mclk': cls.CSI1_MCLK,
            },
            2: {  # Stereo left
                'rst': cls.CSI2_RST,
                'pwdn': cls.CSI2_PWDN,
                'clk': cls.CSI2_CLK,
                'mclk': cls.CSI2_MCLK,
            },
            3: {  # Stereo right (shared CSI2)
                'rst': cls.CSI2_RST,
                'pwdn': cls.CSI2_PWDN,
                'clk': cls.CSI2_CLK,
                'mclk': cls.CSI2_MCLK,
            },
            4: {  # Telephoto
                'rst': cls.CSI3_RST,
                'pwdn': cls.CSI3_PWDN,
                'clk': cls.CSI3_CLK,
                'mclk': cls.CSI3_MCLK,
            },
        }
        return pin_maps.get(camera_id, {})
    
    @classmethod
    def get_display_pins(cls) -> Dict[str, Tuple]:
        """Get DSI display pins."""
        return {
            'rst': cls.DSI_RST,
            'pwdn': cls.DSI_PWDN,
            'bl_pwm': cls.DSI_BL_PWM,
            'tp_rst': cls.DSI_TP_RST,
            'tp_int': cls.DSI_TP_INT,
        }
    
    @classmethod
    def get_can_pins(cls, can_id: int) -> Dict[str, Tuple]:
        """Get CAN bus pins."""
        if can_id == 0:
            return {
                'tx': cls.CAN0_TX,
                'rx': cls.CAN0_RX,
                'stb': cls.CAN0_STB,
            }
        elif can_id == 1:
            return {
                'tx': cls.CAN1_TX,
                'rx': cls.CAN1_RX,
                'stb': cls.CAN1_STB,
            }
        return {}
    
    @classmethod
    def get_uart_device(cls, uart_id: int) -> str:
        """Get UART device path."""
        uart_devices = {
            0: '/dev/ttyS0',  # Debug console
            1: '/dev/ttyS1',  # GPS/BT
            3: '/dev/ttyS3',  # Modem
            4: '/dev/ttyS4',  # OBD/CAN
        }
        return uart_devices.get(uart_id, '/dev/ttyS0')
    
    @classmethod
    def get_i2c_bus(cls, i2c_id: int) -> str:
        """Get I2C bus device path."""
        i2c_buses = {
            0: '/dev/i2c-0',  # PMIC/RTC
            3: '/dev/i2c-3',  # Camera
            5: '/dev/i2c-5',  # Display/Touch
            6: '/dev/i2c-6',  # General purpose
        }
        return i2c_buses.get(i2c_id, '/dev/i2c-0')


# Convenience constants for common GPIO numbers
class GPIO:
    """Pre-calculated GPIO numbers for common pins."""
    
    # System
    POWER_EN = RK3576Pins.get_pin_gpio_number(RK3576Pins.GPIO_POWER_EN)      # 0
    RESET_N = RK3576Pins.get_pin_gpio_number(RK3576Pins.GPIO_RESET_N)        # 1
    
    # LEDs
    LED_POWER = RK3576Pins.get_pin_gpio_number(RK3576Pins.LED_POWER)         # 127
    LED_STATUS = RK3576Pins.get_pin_gpio_number(RK3576Pins.LED_STATUS)       # 126
    LED_ERROR = RK3576Pins.get_pin_gpio_number(RK3576Pins.LED_ERROR)         # 125
    
    # Fan (PWM chip 0, channel 0 - GPIO0_B7)
    FAN_PWM_CHIP = 0
    FAN_PWM_CHAN = 0
    FAN_TACH = RK3576Pins.get_pin_gpio_number(RK3576Pins.FAN_TACH)           # 16
    
    # CAN
    CAN0_STB = RK3576Pins.get_pin_gpio_number(RK3576Pins.CAN0_STB)
    CAN1_STB = RK3576Pins.get_pin_gpio_number(RK3576Pins.CAN1_STB)
