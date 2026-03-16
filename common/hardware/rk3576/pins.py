"""
RK3576 Pin Definitions

Pin mappings for LubanCat-5 RK3576 Premium board.
Based on RongPin SDK documentation and lubancat reference.

5-Camera Configuration:
- CSI0: Road camera (8mm)
- CSI1: Wide road camera (8mm)  
- CSI2: Stereo pair (left/right, 8mm, 160mm baseline)
- CSI3: Telephoto camera (16mm, long-range)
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
    """
    
    # System Control
    GPIO_POWER_EN = ("GPIO0", "A", 0, PinType.GPIO)
    GPIO_RESET_N = ("GPIO0", "A", 1, PinType.GPIO)
    
    # LED Indicators
    LED_POWER = ("GPIO3", "C", 7, PinType.GPIO)
    LED_STATUS = ("GPIO3", "C", 6, PinType.GPIO)
    LED_ERROR = ("GPIO3", "C", 5, PinType.GPIO)
    
    # Fan Control
    FAN_PWM = ("GPIO4", "A", 7, PinType.PWM)  # PWM15
    FAN_TACH = ("GPIO4", "A", 6, PinType.GPIO)
    
    # CAN Bus
    CAN0_TX = ("GPIO2", "B", 0, PinType.CAN)
    CAN0_RX = ("GPIO2", "B", 1, PinType.CAN)
    CAN0_STB = ("GPIO2", "B", 2, PinType.GPIO)
    
    CAN1_TX = ("GPIO2", "B", 3, PinType.CAN)
    CAN1_RX = ("GPIO2", "B", 4, PinType.CAN)
    CAN1_STB = ("GPIO2", "B", 5, PinType.GPIO)
    
    # I2C for Camera/Sensors
    I2C0_SCL = ("GPIO0", "C", 0, PinType.I2C)  # Camera control
    I2C0_SDA = ("GPIO0", "C", 1, PinType.I2C)
    
    I2C1_SCL = ("GPIO0", "C", 2, PinType.I2C)  # PMIC/thermal
    I2C1_SDA = ("GPIO0", "C", 3, PinType.I2C)
    
    I2C2_SCL = ("GPIO2", "A", 0, PinType.I2C)  # GPS/IMU
    I2C2_SDA = ("GPIO2", "A", 1, PinType.I2C)
    
    I2C3_SCL = ("GPIO4", "B", 0, PinType.I2C)  # Display touch
    I2C3_SDA = ("GPIO4", "B", 1, PinType.I2C)
    
    # SPI for GPS/Flash
    SPI0_CLK = ("GPIO1", "A", 0, PinType.SPI)
    SPI0_MOSI = ("GPIO1", "A", 1, PinType.SPI)
    SPI0_MISO = ("GPIO1", "A", 2, PinType.SPI)
    SPI0_CS0 = ("GPIO1", "A", 3, PinType.SPI)
    
    # UART
    UART0_TX = ("GPIO0", "B", 0, PinType.UART)  # Debug console
    UART0_RX = ("GPIO0", "B", 1, PinType.UART)
    
    UART1_TX = ("GPIO3", "A", 0, PinType.UART)  # GPS NEO-M8U
    UART1_RX = ("GPIO3", "A", 1, PinType.UART)
    
    UART2_TX = ("GPIO3", "A", 2, PinType.UART)  # BLE module
    UART2_RX = ("GPIO3", "A", 3, PinType.UART)
    
    # CSI Camera Interfaces (5 cameras)
    # CSI0 - Road camera
    CSI0_RST = ("GPIO1", "B", 0, PinType.GPIO)
    CSI0_PWDN = ("GPIO1", "B", 1, PinType.GPIO)
    CSI0_CLK = ("GPIO1", "B", 2, PinType.GPIO)
    CSI0_MCLK = ("GPIO1", "B", 3, PinType.GPIO)
    
    # CSI1 - Wide road camera
    CSI1_RST = ("GPIO1", "B", 4, PinType.GPIO)
    CSI1_PWDN = ("GPIO1", "B", 5, PinType.GPIO)
    CSI1_CLK = ("GPIO1", "B", 6, PinType.GPIO)
    CSI1_MCLK = ("GPIO1", "B", 7, PinType.GPIO)
    
    # CSI2 - Stereo pair (left/right)
    CSI2_RST = ("GPIO2", "C", 0, PinType.GPIO)
    CSI2_PWDN = ("GPIO2", "C", 1, PinType.GPIO)
    CSI2_CLK = ("GPIO2", "C", 2, PinType.GPIO)
    CSI2_MCLK = ("GPIO2", "C", 3, PinType.GPIO)
    
    # CSI3 - Telephoto camera (NEW for RK3576)
    CSI3_RST = ("GPIO2", "C", 4, PinType.GPIO)
    CSI3_PWDN = ("GPIO2", "C", 5, PinType.GPIO)
    CSI3_CLK = ("GPIO2", "C", 6, PinType.GPIO)
    CSI3_MCLK = ("GPIO2", "C", 7, PinType.GPIO)
    
    # DSI Display Interface (9.3-inch 1600x600)
    DSI_RST = ("GPIO4", "C", 0, PinType.DSI)
    DSI_PWDN = ("GPIO4", "C", 1, PinType.DSI)
    DSI_BL_PWM = ("GPIO4", "C", 2, PinType.PWM)  # Backlight PWM
    DSI_TP_RST = ("GPIO4", "C", 3, PinType.GPIO)  # Touch reset
    DSI_TP_INT = ("GPIO4", "C", 4, PinType.GPIO)  # Touch interrupt
    
    # Power/Thermal
    PMIC_INT = ("GPIO0", "A", 2, PinType.GPIO)
    TEMP_ALERT = ("GPIO0", "A", 3, PinType.GPIO)
    
    # USB
    USB_HUB_RST = ("GPIO3", "B", 0, PinType.GPIO)
    USB_OTG_VBUS = ("GPIO3", "B", 1, PinType.GPIO)
    
    # Storage
    SD_CARD_DET = ("GPIO3", "B", 2, PinType.GPIO)
    EMMC_RST = ("GPIO3", "B", 3, PinType.GPIO)
    
    @classmethod
    def get_pin_name(cls, pin) -> str:
        """Get formatted pin name."""
        bank, group, idx, ptype = pin
        return f"{bank}_{group}{idx}"
    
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
