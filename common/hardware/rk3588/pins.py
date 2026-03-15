"""RK3588 GPIO Pin Definitions for EnhancedOpenPilot (Direct SoC GPIO).

GPIO pin mappings for direct RK3588 SoC GPIO (not via XL9535 expander).
Follows Rockchip GPIO naming convention.

Hardware: EnhancedOpenPilot RK3588 Board (LubanCat-5 BTB with direct GPIO)

Rockchip GPIO Naming Convention:
- GPIO{bank}_{port}{pin}
- Linux GPIO number = bank * 32 + port * 8 + pin
- Ports: A=0, B=1, C=2, D=3

Examples:
- GPIO1_C4 = 1 * 32 + 2 * 8 + 4 = 52
- GPIO0_D6 = 0 * 32 + 3 * 8 + 6 = 30
- GPIO3_B2 = 3 * 32 + 1 * 8 + 2 = 106
"""



def gpio_number(bank: int, port: int, pin: int) -> int:
    """Calculate Linux GPIO number from Rockchip GPIO spec.

    Args:
        bank: GPIO bank (0-4 for RK3588)
        port: Port number (0=A, 1=B, 2=C, 3=D)
        pin: Pin number (0-7)

    Returns:
        Linux GPIO number for sysfs/gpiod
    """
    return bank * 32 + port * 8 + pin


class GPIO:
    """Direct RK3588 SoC GPIO pin definitions.

    Using direct GPIO from RK3588, NOT via XL9535 expander.
    These are the native GPIO pins available on the LubanCat-5 BTB board.
    """

    # ==========================================================================
    # Helper function to define GPIOs
    # ==========================================================================
    @staticmethod
    def _gpio(bank: int, port_letter: str, pin: int) -> int:
        """Helper to define GPIO by bank, port letter, and pin."""
        port_map = {'A': 0, 'B': 1, 'C': 2, 'D': 3}
        port = port_map.get(port_letter.upper(), 0)
        return gpio_number(bank, port, pin)

    # ==========================================================================
    # Available GPIOs on LubanCat-5 BTB (Direct SoC GPIO)
    # Based on RK3588 datasheet and LubanCat-5 schematic
    # ==========================================================================

    # 40-Pin Header GPIOs (commonly available)
    # These are typically GPIO0, GPIO1, GPIO3, GPIO4 banks

    # GPIO0 (0-31)
    GPIO0_A0 = _gpio(0, 'A', 0)   # Pin 0
    GPIO0_A1 = _gpio(0, 'A', 1)   # Pin 1
    GPIO0_A2 = _gpio(0, 'A', 2)   # Pin 2
    GPIO0_A3 = _gpio(0, 'A', 3)   # Pin 3
    GPIO0_A4 = _gpio(0, 'A', 4)   # Pin 4
    GPIO0_A5 = _gpio(0, 'A', 5)   # Pin 5
    GPIO0_A6 = _gpio(0, 'A', 6)   # Pin 6
    GPIO0_A7 = _gpio(0, 'A', 7)   # Pin 7

    GPIO0_B0 = _gpio(0, 'B', 0)   # Pin 8
    GPIO0_B1 = _gpio(0, 'B', 1)   # Pin 9
    GPIO0_B2 = _gpio(0, 'B', 2)   # Pin 10
    GPIO0_B3 = _gpio(0, 'B', 3)   # Pin 11
    GPIO0_B4 = _gpio(0, 'B', 4)   # Pin 12
    GPIO0_B5 = _gpio(0, 'B', 5)   # Pin 13
    GPIO0_B6 = _gpio(0, 'B', 6)   # Pin 14
    GPIO0_B7 = _gpio(0, 'B', 7)   # Pin 15

    GPIO0_C0 = _gpio(0, 'C', 0)   # Pin 16
    GPIO0_C1 = _gpio(0, 'C', 1)   # Pin 17
    GPIO0_C2 = _gpio(0, 'C', 2)   # Pin 18
    GPIO0_C3 = _gpio(0, 'C', 3)   # Pin 19
    GPIO0_C4 = _gpio(0, 'C', 4)   # Pin 20
    GPIO0_C5 = _gpio(0, 'C', 5)   # Pin 21
    GPIO0_C6 = _gpio(0, 'C', 6)   # Pin 22
    GPIO0_C7 = _gpio(0, 'C', 7)   # Pin 23

    GPIO0_D0 = _gpio(0, 'D', 0)   # Pin 24
    GPIO0_D1 = _gpio(0, 'D', 1)   # Pin 25
    GPIO0_D2 = _gpio(0, 'D', 2)   # Pin 26
    GPIO0_D3 = _gpio(0, 'D', 3)   # Pin 27
    GPIO0_D4 = _gpio(0, 'D', 4)   # Pin 28
    GPIO0_D5 = _gpio(0, 'D', 5)   # Pin 29
    GPIO0_D6 = _gpio(0, 'D', 6)   # Pin 30
    GPIO0_D7 = _gpio(0, 'D', 7)   # Pin 31

    # GPIO1 (32-63)
    GPIO1_A0 = _gpio(1, 'A', 0)   # Pin 32
    GPIO1_A1 = _gpio(1, 'A', 1)   # Pin 33
    GPIO1_A2 = _gpio(1, 'A', 2)   # Pin 34
    GPIO1_A3 = _gpio(1, 'A', 3)   # Pin 35
    GPIO1_A4 = _gpio(1, 'A', 4)   # Pin 36
    GPIO1_A5 = _gpio(1, 'A', 5)   # Pin 37
    GPIO1_A6 = _gpio(1, 'A', 6)   # Pin 38
    GPIO1_A7 = _gpio(1, 'A', 7)   # Pin 39

    GPIO1_B0 = _gpio(1, 'B', 0)   # Pin 40
    GPIO1_B1 = _gpio(1, 'B', 1)   # Pin 41
    GPIO1_B2 = _gpio(1, 'B', 2)   # Pin 42
    GPIO1_B3 = _gpio(1, 'B', 3)   # Pin 43
    GPIO1_B4 = _gpio(1, 'B', 4)   # Pin 44
    GPIO1_B5 = _gpio(1, 'B', 5)   # Pin 45
    GPIO1_B6 = _gpio(1, 'B', 6)   # Pin 46
    GPIO1_B7 = _gpio(1, 'B', 7)   # Pin 47

    GPIO1_C0 = _gpio(1, 'C', 0)   # Pin 48
    GPIO1_C1 = _gpio(1, 'C', 1)   # Pin 49
    GPIO1_C2 = _gpio(1, 'C', 2)   # Pin 50
    GPIO1_C3 = _gpio(1, 'C', 3)   # Pin 51
    GPIO1_C4 = _gpio(1, 'C', 4)   # Pin 52
    GPIO1_C5 = _gpio(1, 'C', 5)   # Pin 53
    GPIO1_C6 = _gpio(1, 'C', 6)   # Pin 54
    GPIO1_C7 = _gpio(1, 'C', 7)   # Pin 55

    GPIO1_D0 = _gpio(1, 'D', 0)   # Pin 56
    GPIO1_D1 = _gpio(1, 'D', 1)   # Pin 57
    GPIO1_D2 = _gpio(1, 'D', 2)   # Pin 58
    GPIO1_D3 = _gpio(1, 'D', 3)   # Pin 59
    GPIO1_D4 = _gpio(1, 'D', 4)   # Pin 60
    GPIO1_D5 = _gpio(1, 'D', 5)   # Pin 61
    GPIO1_D6 = _gpio(1, 'D', 6)   # Pin 62
    GPIO1_D7 = _gpio(1, 'D', 7)   # Pin 63

    # GPIO3 (96-127) - Note: GPIO2 is typically reserved/internal
    GPIO3_A0 = _gpio(3, 'A', 0)   # Pin 96
    GPIO3_A1 = _gpio(3, 'A', 1)   # Pin 97
    GPIO3_A2 = _gpio(3, 'A', 2)   # Pin 98
    GPIO3_A3 = _gpio(3, 'A', 3)   # Pin 99
    GPIO3_A4 = _gpio(3, 'A', 4)   # Pin 100
    GPIO3_A5 = _gpio(3, 'A', 5)   # Pin 101
    GPIO3_A6 = _gpio(3, 'A', 6)   # Pin 102
    GPIO3_A7 = _gpio(3, 'A', 7)   # Pin 103

    GPIO3_B0 = _gpio(3, 'B', 0)   # Pin 104
    GPIO3_B1 = _gpio(3, 'B', 1)   # Pin 105
    GPIO3_B2 = _gpio(3, 'B', 2)   # Pin 106
    GPIO3_B3 = _gpio(3, 'B', 3)   # Pin 107
    GPIO3_B4 = _gpio(3, 'B', 4)   # Pin 108
    GPIO3_B5 = _gpio(3, 'B', 5)   # Pin 109
    GPIO3_B6 = _gpio(3, 'B', 6)   # Pin 110
    GPIO3_B7 = _gpio(3, 'B', 7)   # Pin 111

    GPIO3_C0 = _gpio(3, 'C', 0)   # Pin 112
    GPIO3_C1 = _gpio(3, 'C', 1)   # Pin 113
    GPIO3_C2 = _gpio(3, 'C', 2)   # Pin 114
    GPIO3_C3 = _gpio(3, 'C', 3)   # Pin 115
    GPIO3_C4 = _gpio(3, 'C', 4)   # Pin 116
    GPIO3_C5 = _gpio(3, 'C', 5)   # Pin 117
    GPIO3_C6 = _gpio(3, 'C', 6)   # Pin 118
    GPIO3_C7 = _gpio(3, 'C', 7)   # Pin 119

    GPIO3_D0 = _gpio(3, 'D', 0)   # Pin 120
    GPIO3_D1 = _gpio(3, 'D', 1)   # Pin 121
    GPIO3_D2 = _gpio(3, 'D', 2)   # Pin 122
    GPIO3_D3 = _gpio(3, 'D', 3)   # Pin 123
    GPIO3_D4 = _gpio(3, 'D', 4)   # Pin 124
    GPIO3_D5 = _gpio(3, 'D', 5)   # Pin 125
    GPIO3_D6 = _gpio(3, 'D', 6)   # Pin 126
    GPIO3_D7 = _gpio(3, 'D', 7)   # Pin 127

    # GPIO4 (128-159)
    GPIO4_A0 = _gpio(4, 'A', 0)   # Pin 128
    GPIO4_A1 = _gpio(4, 'A', 1)   # Pin 129
    GPIO4_A2 = _gpio(4, 'A', 2)   # Pin 130
    GPIO4_A3 = _gpio(4, 'A', 3)   # Pin 131
    GPIO4_A4 = _gpio(4, 'A', 4)   # Pin 132
    GPIO4_A5 = _gpio(4, 'A', 5)   # Pin 133
    GPIO4_A6 = _gpio(4, 'A', 6)   # Pin 134
    GPIO4_A7 = _gpio(4, 'A', 7)   # Pin 135

    # ==========================================================================
    # EOP Hardware-Specific Pin Assignments
    # Customize these based on your specific board layout
    # ==========================================================================

    # GPS Module (if hardware has power control)
    GPS_PWR_EN = None  # Set to actual GPIO number if available
    GPS_RST_N = None   # Set to actual GPIO number if available

    # Display/Touch
    DISP_RST_N = None  # Display reset
    TP_INT = None      # Touch panel interrupt
    TP_RST = None      # Touch panel reset

    # Camera Control (if hardware supports it)
    CAM0_PWR_EN = None  # Front camera power
    CAM0_RST_N = None   # Front camera reset
    CAM1_PWR_EN = None  # Wide camera power
    CAM1_RST_N = None   # Wide camera reset

    # CAN Transceivers (if hardware has enable/standby pins)
    CAN0_EN = None     # CAN0 transceiver enable
    CAN0_STB = None    # CAN0 transceiver standby
    CAN1_EN = None     # CAN1 transceiver enable
    CAN1_STB = None    # CAN1 transceiver standby

    # LED Indicators
    LED_STATUS = None  # Status LED
    LED_ERROR = None   # Error LED

    # IMU Interrupt
    IMU_INT = _gpio(0, 'D', 3)  # GPIO0_D3 (Pin 27)

    # Fan Control (if not using PWM)
    FAN_EN = None      # Fan enable (on/off control)


class GPIOBank:
    """RK3588 GPIO bank information."""
    GPIO0_BASE = 0
    GPIO1_BASE = 32
    GPIO2_BASE = 64   # Typically reserved for internal use
    GPIO3_BASE = 96
    GPIO4_BASE = 128


class PinmuxFunction:
    """Common pinmux functions for RK3588 GPIOs."""
    GPIO = "gpio"
    UART = "uart"
    I2C = "i2c"
    SPI = "spi"
    PWM = "pwm"
    CAN = "can"
    I2S = "i2s"


def get_gpiochip_line(gpio_num: int) -> tuple[int, int]:
    """Convert GPIO number to (gpiochip_id, line_offset) for libgpiod.

    Args:
        gpio_num: Linux GPIO number (0-159 for RK3588)

    Returns:
        Tuple of (gpiochip_id, line_offset)
    """
    if gpio_num < 32:
        return (0, gpio_num)
    elif gpio_num < 64:
        return (1, gpio_num - 32)
    elif gpio_num < 96:
        return (2, gpio_num - 64)
    elif gpio_num < 128:
        return (3, gpio_num - 96)
    elif gpio_num < 160:
        return (4, gpio_num - 128)
    else:
        raise ValueError(f"Invalid GPIO number {gpio_num} for RK3588")


def from_rockchip_name(name: str) -> int:
    """Convert Rockchip GPIO name to Linux GPIO number.

    Args:
        name: Rockchip name like "GPIO1_C4", "gpio1_c4", "1C4"

    Returns:
        Linux GPIO number
    """
    name = name.upper().strip()
    if name.startswith("GPIO"):
        name = name[4:]  # Remove "GPIO" prefix

    # Parse bank, port, pin
    if len(name) >= 3:
        bank = int(name[0])
        port = ord(name[1]) - ord('A')
        pin = int(name[2:])
        return gpio_number(bank, port, pin)

    raise ValueError(f"Invalid Rockchip GPIO name: {name}")
