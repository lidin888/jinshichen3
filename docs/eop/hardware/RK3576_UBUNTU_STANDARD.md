# RK3576 Ubuntu Standard Implementation

> **Date:** 2026-03-16  
> **Approach:** Follow Ubuntu/Debian standard Linux interfaces only  
> **Warning:** Vendor-specific `/proc/rp_*` interfaces will NOT be used

---

## 1. Ubuntu Standard vs Vendor-Specific

### Our Decision: Ubuntu Standard ONLY

| Component | Ubuntu Standard | RongPin Vendor | EOP Choice |
|-----------|-----------------|----------------|------------|
| **GPIO** | `/sys/class/gpio/` | `/proc/rp_gpio/` | ✅ Ubuntu |
| **PWM** | `/sys/class/pwm/` | `/proc/rp_gpio/` | ✅ Ubuntu |
| **Fan** | `/sys/class/thermal/` or PWM | `/proc/rp_fan/` | ✅ Ubuntu |
| **NPU** | `/sys/class/devfreq/*.npu` | Same | ✅ Ubuntu |
| **Camera** | V4L2 `/dev/video*` | Same | ✅ Ubuntu |
| **UART** | `/dev/ttyS*`, `/dev/ttyUSB*` | Same | ✅ Ubuntu |
| **GPS RTK** | ZED-F9P + EC25 NTRIP | N/A | ✅ Ubuntu CDC-ACM |
| **I2C** | `/dev/i2c-*` | Same | ✅ Ubuntu |
| **SPI** | `/dev/spidev*` | Same | ✅ Ubuntu |

### Why Ubuntu Standard?
1. **Portability** - Works on any Ubuntu/Debian installation
2. **Documentation** - Well-documented Linux kernel interfaces
3. **Maintenance** - No vendor-specific code to maintain
4. **Updates** - Survives kernel updates without vendor patches

---

## 2. Concerns with Ubuntu-Only Approach

### ⚠️ Potential Issues

| Concern | Impact | Mitigation |
|---------|--------|------------|
| **GPIO numbering** | Pin numbers differ from vendor docs | Create mapping table |
| **Camera sensors** | May need manual driver loading | Document modprobe commands |
| **NPU drivers** | RKNPU2 may not be in mainline | Use Rockchip's PPA or build DKMS |
| **Device tree** | Vendor DTB vs upstream DTB | Use vendor DTB with Ubuntu kernel |
| **Fan control** | Thermal zones may differ | Probe available zones at runtime |

### Required Drivers (Ubuntu)

```bash
# Camera (V4L2)
sudo apt install v4l-utils
sudo modprobe ov5647  # or specific sensor driver

# NPU (Rockchip)
# From Rockchip's PPA or build from source
git clone https://github.com/rockchip-linux/rknpu2.git
cd rknpu2 && sudo ./install.sh

# CAN (SocketCAN)
sudo apt install can-utils
sudo modprobe can
sudo modprobe can_raw
sudo modprobe mcp251x  # or specific CAN controller

# GPU (Mali G52)
# Use panfrost (mainline) or Rockchip's Mali driver
sudo apt install libegl-mesa0 libgbm1
```

---

## 3. GPIO Pin Differences: RK3588 vs RK3576

### RK3588 GPIO (LubanCat) - Reference

| Pin | Function | GPIO Number | Notes |
|-----|----------|-------------|-------|
| 3 | I2C3_SDA | GPIO1_B7 | Camera I2C |
| 5 | I2C3_SCL | GPIO1_C0 | Camera I2C |
| 7 | GPIO4_A0 | 128 | General purpose |
| 11 | GPIO4_A1 | 129 | General purpose |
| 13 | GPIO4_A2 | 130 | General purpose |
| 15 | GPIO4_A3 | 131 | General purpose |
| 19 | SPI1_MOSI | GPIO4_B0 | SPI |
| 21 | SPI1_MISO | GPIO4_B1 | SPI |
| 23 | SPI1_CLK | GPIO4_B2 | SPI |
| 27 | I2C5_SDA | GPIO1_B5 | Display I2C |
| 29 | I2C5_SCL | GPIO1_B6 | Display I2C |

### RK3576 GPIO (RongPin) - **DIFFERENT!**

| Pin | Function | GPIO Bank | GPIO Number | Notes |
|-----|----------|-----------|-------------|-------|
| 3 | I2C3_SDA_M0 | GPIO0_B7 | 15 | Camera I2C |
| 5 | I2C3_SCL_M0 | GPIO0_C0 | 16 | Camera I2C |
| 7 | GPIO0_A0 | 0 | 0 | General purpose |
| 11 | GPIO0_A1 | 0 | 1 | General purpose |
| 13 | GPIO0_A2 | 0 | 2 | General purpose |
| 15 | GPIO0_A3 | 0 | 3 | General purpose |
| 19 | SPI0_MOSI_M1 | GPIO3_B7 | 119 | SPI |
| 21 | SPI0_MISO_M1 | GPIO3_C0 | 120 | SPI |
| 23 | SPI0_CLK_M1 | GPIO3_C1 | 121 | SPI |
| 27 | I2C5_SDA_M0 | GPIO0_B5 | 13 | Display I2C |
| 29 | I2C5_SCL_M0 | GPIO0_B6 | 14 | Display I2C |

### GPIO Number Calculation

**Formula:** `gpio_number = (bank * 32) + (port * 8) + pin`

Where:
- `bank` = 0-4 (GPIO0-GPIO4)
- `port` = 0-3 (A-D)
- `pin` = 0-7

**Examples:**
```
RK3588 GPIO4_A0 = (4 * 32) + (0 * 8) + 0 = 128
RK3576 GPIO0_A0 = (0 * 32) + (0 * 8) + 0 = 0
RK3576 GPIO0_B7 = (0 * 32) + (1 * 8) + 7 = 15
```

---

## 4. GPS RTK Implementation

### ZED-F9P + EC25 Architecture (RK3576)

```
┌─────────────────────────────────────────────────────────────────┐
│              RTK GPS ARCHITECTURE (RK3576)                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌───────────────┐      ┌───────────────┐      ┌─────────────┐ │
│  │  NTRIP Caster │◄────►│   EC25 4G     │◄────►│  RK3576     │ │
│  │  (Internet)   │      │  USB CDC-ACM  │      │  NTRIP Client│ │
│  └───────────────┘      └───────────────┘      └──────┬──────┘ │
│                                                        │        │
│                              RTCM 3.x corrections     │        │
│                              (USB /dev/ttyUSB*)       │        │
│                                                        ▼        │
│                                               ┌─────────────┐  │
│                                               │  UART1      │  │
│                                               │  /dev/ttyS1 │  │
│                                               │  115200 baud│  │
│                                               └──────┬──────┘  │
│                                                      │          │
│                                               UBX/NMEA/RTCM     │
│                                                      │          │
│                                                      ▼          │
│                                               ┌─────────────┐  │
│                                               │ ZED-F9P-04B │  │
│                                               │ RTK Solution│  │
│                                               │  ~2cm acc   │  │
│                                               └─────────────┘  │
│                                                                  │
│  Debug Console: UART0 /dev/ttyS0 (preserved)                    │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Required Drivers

```bash
# USB Serial for EC25 modem
sudo modprobe usbserial
sudo modprobe cdc_acm

# Verify EC25 enumeration
ls -la /dev/ttyUSB*   # Should show ttyUSB0-3

# ZED-F9P UART (no driver needed - standard 8250)
stty -F /dev/ttyS1 115200 cs8 -cstopb -parenb
```

### NTRIP Client Setup

```python
# system/ubloxd/ec25_ntrip.py
# Runs as thread in pigeond, connects to NTRIP caster via EC25

NTRIP_CASTER = "rtk2go.com"      # Free public caster
NTRIP_PORT = 2101
MOUNTPOINT = "YOUR_MOUNTPOINT"   # Local base station
USERNAME = "your_email"          # rtk2go registration
PASSWORD = "your_password"
```

### UART Baud Rate Negotiation

**ZED-F9P Factory Default:** 38400 baud  
**Operating Rate:** 115200 baud

```python
# Initialization sequence (required)
def init_zedf9p():
    # 1. Open at factory default
    ser = serial.Serial('/dev/ttyS1', 38400)
    
    # 2. Send UBX-CFG-PRT to set 115200
    ser.write(ubx_cfg_prt_115200)
    time.sleep(0.1)
    
    # 3. Reopen at operating rate
    ser.close()
    ser = serial.Serial('/dev/ttyS1', 115200)
    
    return ser
```

---

## 5. UART Pin Differences

### RK3588 UART

| UART | TX | RX | CTS | RTS | Device |
|------|----|----|-----|-----|--------|
| UART0 | GPIO4_B0 | GPIO4_B1 | - | - | /dev/ttyS0 |
| UART1 | GPIO4_B2 | GPIO4_B3 | GPIO4_B4 | GPIO4_B5 | /dev/ttyS1 |
| UART3 | GPIO3_B5 | GPIO3_B6 | - | - | /dev/ttyS3 |
| UART4 | GPIO3_B7 | GPIO3_C0 | - | - | /dev/ttyS4 |
| UART5 | GPIO3_C1 | GPIO3_C2 | - | - | /dev/ttyS5 |

### RK3576 UART - **DIFFERENT!**

| UART | TX | RX | CTS | RTS | Device | Notes |
|------|----|----|-----|-----|--------|-------|
| UART0 | GPIO0_B7 | GPIO0_C0 | - | - | /dev/ttyS0 | Debug console |
| UART1 | GPIO0_C1 | GPIO0_C2 | GPIO0_C3 | GPIO0_C4 | /dev/ttyS1 | GPS/BT |
| UART3 | GPIO3_A4 | GPIO3_A5 | - | - | /dev/ttyS3 | Modem |
| UART4 | GPIO3_A6 | GPIO3_A7 | - | - | /dev/ttyS4 | OBD/CAN |
| UART5 | GPIO3_B0 | GPIO3_B1 | - | - | /dev/ttyS5 | Expansion |

### UART Usage in EOP

```python
# system/hardware/rk3576/uart.py
class RK3576UART:
    """RK3576 UART configuration."""
    
    UART_PORTS = {
        'gps': '/dev/ttyS1',      # GPS module
        'modem': '/dev/ttyS3',    # 4G/5G modem
        'obd': '/dev/ttyS4',      # OBD-II/CAN adapter
        'expansion': '/dev/ttyS5', # User expansion
    }
    
    DEFAULT_BAUDRATES = {
        'gps': 9600,
        'modem': 115200,
        'obd': 115200,
        'expansion': 115200,
    }
```

---

## 5. I2C Bus Differences

### RK3588 I2C

| Bus | SDA | SCL | Usage |
|-----|-----|-----|-------|
| I2C3 | GPIO1_B7 | GPIO1_C0 | Camera sensors |
| I2C5 | GPIO1_B5 | GPIO1_B6 | Display/Touch |
| I2C6 | GPIO4_B0 | GPIO4_B1 | General purpose |
| I2C7 | GPIO4_B2 | GPIO4_B3 | General purpose |

### RK3576 I2C - **DIFFERENT!**

| Bus | SDA | SCL | Usage | Device |
|-----|-----|-----|-------|--------|
| I2C0 | GPIO0_B7 | GPIO0_C0 | PMIC/RTC | /dev/i2c-0 |
| I2C3 | GPIO0_B7 | GPIO0_C0 | Camera sensors | /dev/i2c-3 |
| I2C5 | GPIO0_B5 | GPIO0_B6 | Display/Touch | /dev/i2c-5 |
| I2C6 | GPIO3_B7 | GPIO3_C0 | General purpose | /dev/i2c-6 |

```python
# system/hardware/rk3576/i2c.py
class RK3576I2C:
    """RK3576 I2C bus configuration."""
    
    I2C_BUSSES = {
        'pmic': '/dev/i2c-0',
        'camera': '/dev/i2c-3',
        'display': '/dev/i2c-5',
        'general': '/dev/i2c-6',
    }
    
    CAMERA_I2C_ADDRESSES = {
        'ox03c10': 0x6C,  # Main camera
        'ov5647': 0x36,   # Alternative sensor
    }
```

---

## 6. Implementation: Ubuntu-Standard Only

### GPIO Implementation

```python
# common/hardware/rk3576/gpio.py
import os
from pathlib import Path

class RK3576GPIO:
    """RK3576 GPIO using standard Linux sysfs (Ubuntu-compatible).
    
    IMPORTANT: GPIO numbers are DIFFERENT from RK3588!
    """
    
    GPIO_BASE = Path('/sys/class/gpio')
    
    # RK3576 GPIO pin mappings (different from RK3588!)
    PINS = {
        'fan_pwm': 15,      # GPIO0_B7
        'led_status': 0,    # GPIO0_A0
        'led_error': 1,     # GPIO0_A1
        'can_stby': 2,      # GPIO0_A2
        'expansion_1': 3,   # GPIO0_A3
        'expansion_2': 4,   # GPIO0_A4
    }
    
    def export(self, pin: int) -> bool:
        """Export GPIO pin for use."""
        try:
            (self.GPIO_BASE / 'export').write_text(str(pin))
            return True
        except Exception:
            return False
    
    def set_direction(self, pin: int, direction: str) -> bool:
        """Set pin direction: 'in' or 'out'."""
        try:
            pin_path = self.GPIO_BASE / f'gpio{pin}' / 'direction'
            pin_path.write_text(direction)
            return True
        except Exception:
            return False
    
    def set_value(self, pin: int, value: int) -> bool:
        """Set pin value (0 or 1)."""
        try:
            value_path = self.GPIO_BASE / f'gpio{pin}' / 'value'
            value_path.write_text(str(value))
            return True
        except Exception:
            return False
    
    def get_value(self, pin: int) -> int:
        """Read pin value."""
        try:
            value_path = self.GPIO_BASE / f'gpio{pin}' / 'value'
            return int(value_path.read_text().strip())
        except Exception:
            return -1
```

### Fan Control (Standard PWM)

```python
# system/hardware/rk3576/fan.py
from pathlib import Path

class RK3576Fan:
    """RK3576 fan control using standard PWM (Ubuntu-compatible)."""
    
    PWM_CHIP = 0  # pwmchip0
    PWM_CHANNEL = 0  # pwm0
    
    PWM_BASE = Path('/sys/class/pwm')
    
    def __init__(self):
        self._pwm_path = self.PWM_BASE / f'pwmchip{self.PWM_CHIP}' / f'pwm{self.PWM_CHANNEL}'
        self._period_ns = 25000  # 40 kHz
        self._initialized = False
    
    def initialize(self) -> bool:
        """Initialize PWM for fan control."""
        try:
            chip_path = self.PWM_BASE / f'pwmchip{self.PWM_CHIP}'
            
            # Export PWM channel if not already exported
            if not self._pwm_path.exists():
                (chip_path / 'export').write_text(str(self.PWM_CHANNEL))
            
            # Set period
            (self._pwm_path / 'period').write_text(str(self._period_ns))
            
            # Set initial duty cycle (50%)
            self.set_speed(50)
            
            # Enable PWM
            (self._pwm_path / 'enable').write_text('1')
            
            self._initialized = True
            return True
        except Exception as e:
            print(f"Fan init failed: {e}")
            return False
    
    def set_speed(self, percentage: float) -> bool:
        """Set fan speed (0-100%)."""
        try:
            duty_ns = int(self._period_ns * (percentage / 100.0))
            (self._pwm_path / 'duty_cycle').write_text(str(duty_ns))
            return True
        except Exception:
            return False
```

---

## 7. Summary Table: RK3588 vs RK3576

| Feature | RK3588 (LubanCat) | RK3576 (RongPin) | Different? |
|---------|-------------------|------------------|------------|
| **Brand** | LubanCat | RongPin | ✅ Yes |
| **RAM** | 8GB LPDDR4X | 8GB LPDDR4X | ❌ Same |
| **NPU** | 6 TOPS (3 cores) | 6 TOPS (3 cores) | ❌ Same |
| **GPU** | Mali-G610 | Mali-G52 | ✅ Yes |
| **GPIO Bank** | GPIO4 for expansion | GPIO0 for expansion | ✅ Yes |
| **UART0** | /dev/ttyS0 | /dev/ttyS0 | ❌ Same |
| **UART1** | GPIO4 | GPIO0 | ✅ Yes |
| **I2C Camera** | I2C3 | I2C3 | ❌ Same bus, different pins |
| **Cameras** | 4x (OX03C10 + GC4653) | 5x (OX03C10 + GC4653) | ✅ Yes |
| **Stereo Baseline** | 80mm | 160mm | ✅ Yes |
| **Display** | 7-inch | 9.3-inch ultrawide | ✅ Yes |

---

## 8. Required Code Changes

### 1. Update GPIO pin numbers
```python
# common/hardware/rk3576/pins.py
# OLD (copy-pasted from RK3588):
# FAN_PWM = 128  # GPIO4_A0

# NEW (correct for RK3576):
FAN_PWM = 15  # GPIO0_B7
```

### 2. Update UART device mappings
```python
# system/hardware/rk3576/uart.py
# RK3588: UART1 on GPIO4
# RK3576: UART1 on GPIO0
```

### 3. Update camera I2C addresses if needed
```python
# Verify OX03C10 (0x6C) and GC4653 (0x29) I2C addresses
```

---

## 9. Concerns Summary

| Concern | Severity | Mitigation |
|---------|----------|------------|
| GPIO pins different | Medium | Create correct pin mapping table |
| UART pins different | Low | Update device paths |
| Mali G52 vs G610 | Low | Both use panfrost or vendor driver |
| 5th camera support | Medium | Add telephoto to v4l2d |
| Vendor drivers missing | Medium | Document driver installation |

**Overall:** Using Ubuntu standard is the right approach. Main work is updating pin mappings for RK3576.
