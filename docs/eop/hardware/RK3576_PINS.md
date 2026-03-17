# LubanCat RK3576 Premium Hardware Pin Interfaces

> **Platform:** Rockchip RK3576 Premium (5-camera + telephoto)  
> **Display:** 9.3-inch DSI 1600x600 (ultrawide)  
> **GPS:** ZED-F9P-04B RTK Module  
> **Cellular:** Quectel EC25 4G Modem (USB)

This document serves as the authoritative mapping for hardware-level software interactions on the RK3576 Premium platform for the EOP project.

---

## 1. Pin Mapping Philosophy

**Key Difference from RK3588:** RK3576 uses **GPIO0** for GPS/UART1 (vs GPIO4 on RK3588). This is a critical hardware difference that affects GPS HAL implementation.

| System | RK3588 | RK3576 | Impact |
|--------|--------|--------|--------|
| UART1 (GPS) | GPIO4 | **GPIO0** | ⚠️ Different device tree |
| UART0 (Debug) | GPIO4 | **GPIO0** | ✅ Same pins, same use |
| Fan PWM | GPIO4 | **GPIO0** | ⚠️ Different GPIO chip |

---

## 2. Camera MIPI Interfaces (CSI)

The RK3576 ISP supports 5 camera channels (vs 4 on RK3588).

| Camera | Sensor | Lens | Bus | Device Node | Notes |
|--------|--------|------|-----|-------------|-------|
| **Road** | OX03C10 | 8mm | CSI0 | `/dev/video0` | Primary driving |
| **Wide Road** | OX03C10 | 1.7mm | CSI1 | `/dev/video1` | 150° peripheral |
| **Stereo Left** | GC4653 | 3.6mm | CSI2 | `/dev/video22` | Master, 160mm baseline |
| **Stereo Right** | GC4653 | 3.6mm | CSI3 | `/dev/video31` | Slave, 160mm baseline |
| **Telephoto** | OX03C10 | **16mm** | CSI4 | `/dev/video4` | **Long-range 30-300m** |

**Stereo Baseline:** 160mm (vs 80mm on RK3588) = 2× depth accuracy

---

## 3. Serial Interfaces (UART)

**Critical:** RK3576 UART1 is on **GPIO0**, not GPIO4 like RK3588.

| Interface | Device | GPIO | Speed | Purpose | Notes |
|-----------|--------|------|-------|---------|-------|
| **UART0** | `/dev/ttyS0` | GPIO0_B7/C0 | 1500000 | **Debug Console** | **Keep enabled!** |
| **UART1** | `/dev/ttyS1` | **GPIO0_C1/C2** | **115200** | **ZED-F9P GPS** | **Different from RK3588** |
| UART3 | `/dev/ttyS3` | GPIO3_A4/A5 | 115200 | EC25 modem AT | Optional |
| UART4 | `/dev/ttyS4` | GPIO3_A6/A7 | 115200 | OBD/CAN adapter | Expansion |
| UART5 | `/dev/ttyS5` | GPIO3_B0/B1 | 115200 | User expansion | - |

### 3.1 ZED-F9P RTK Connection

```
┌─────────────────────────────────────────────────────────────────┐
│              ZED-F9P-04B RTK GPS CONNECTION                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  RK3576                          ZED-F9P-04B                    │
│  ─────────────────────────────────────────────                   │
│                                                                  │
│  UART1_TX (GPIO0_C1)  ───────►  UART1_RX (UBX/NMEA/RTCM)        │
│  UART1_RX (GPIO0_C2)  ◄───────  UART1_TX (UBX/NMEA)             │
│                                                                  │
│  GPS_PWR_EN (GPIO0_A5) ──────►  VCC (3.3V enable)               │
│  GPS_RST_N (GPIO0_A6)  ──────►  RESET_N (active low)            │
│                                                                  │
│  3.3V ───────────────────────►  VCC, VCC_RF (active antenna)    │
│  GND ────────────────────────►  GND                             │
│                                                                  │
│  Active Antenna (mandatory):                                    │
│  3.3V Bias-T ─────────────────► ANT (L1/L2 multi-band)          │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 Baud Rate Configuration

**ZED-F9P Factory Default:** 38400 baud (ROM setting, cannot change)  
**Operating Baud:** 115200 baud (configured at runtime)

```python
# Initialization sequence (pigeond.py)
1. Open /dev/ttyS1 at 38400 baud (factory default)
2. Send UBX-CFG-PRT to configure 115200 baud
3. Close and reopen at 115200 baud
4. All subsequent communication at 115200
```

---

## 4. USB Interfaces

| Device | Type | Purpose | Driver |
|--------|------|---------|--------|
| `/dev/ttyUSB0` | CDC-ACM | EC25 diagnostics | usb-serial |
| `/dev/ttyUSB1` | CDC-ACM | EC25 GPS (unused) | usb-serial |
| `/dev/ttyUSB2` | CDC-ACM | **EC25 AT commands** | usb-serial |
| `/dev/ttyUSB3` | CDC-ACM | **EC25 PPP/data** | usb-serial |
| `/dev/cdc-wdm0` | QMI | EC25 QMI interface | qmi_wwan |
| `/dev/bus/usb/001/*` | USB | USB hub/devices | - |

### 4.1 EC25 4G Modem (NTRIP Client)

```
┌─────────────────────────────────────────────────────────────────┐
│              EC25 4G MODEM - NTRIP RTK CORRECTIONS               │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  EC25 (USB)                      Internet                       │
│  ─────────────────────────────────────────────                   │
│                                                                  │
│  /dev/ttyUSB2 (AT)  ◄────────►  4G LTE Network                  │
│  /dev/ttyUSB3 (PPP) ◄────────►  NTRIP Caster (RTK2Go, etc)      │
│                                                                  │
│  Data Flow:                                                      │
│  NTRIP Caster ──► EC25 ──► USB ──► pigeond ──► UART1 ──► ZED-F9P│
│                                                                  │
│  RTCM 3.x corrections injected into ZED-F9P UART1:              │
│  - RTCM 1002 (GPS L1)                                           │
│  - RTCM 1010 (GLONASS L1)                                       │
│  - RTCM 1006 (station coordinates)                              │
│  - RTCM 1033 (receiver/antenna descriptors)                     │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 5. I2C Bus Mapping

| Bus | Device | Address | Function | Notes |
|-----|--------|---------|----------|-------|
| **I2C0** | LSM6DS3 | `0x6A` | IMU (Accel/Gyro 104Hz) | A76 core interrupt |
| **I2C0** | MMC5603NJ | `0x30` | Magnetometer | Optional |
| **I2C0** | BM8563 | `0x51` | RTC (Time Sync) | Battery backup |
| **I2C3** | OX03C10 | Config | Road/Wide/Tele cameras | MIPI CSI control |
| **I2C5** | Touch | Config | Display touch controller | DSI interface |

---

## 6. Critical GPIO Assignments

**GPIO Naming:** GPIO{bank}_{group}{index}  
**Calculation:** gpio_num = (bank × 32) + (group × 8) + index  
**Group:** A=0, B=1, C=2, D=3

| Pin Name | RK3576 GPIO | GPIO Number | Direction | Logic | Purpose |
|----------|-------------|-------------|-----------|-------|---------|
| `IMU_INT` | GPIO0_D3 | 27 | Input | Rising | LSM6DS3 interrupt |
| `GPS_PWR_EN` | **GPIO0_A5** | **5** | Output | High=On | ZED-F9P power |
| `GPS_RST_N` | **GPIO0_A6** | **6** | Output | Low=Reset | ZED-F9P reset |
| `GPS_SAFEBOOT_N` | GPIO0_A7 | 7 | Output | High=Normal | Safeboot mode |
| `FAN_PWM` | GPIO0_B7 | 15 | Output | PWM | Cooling fan |
| `FAN_TACH` | GPIO0_C0 | 16 | Input | Pulse | Fan RPM |
| `CAN0_STB` | GPIO2_B2 | 82 | Output | Low=Active | CAN0 standby |
| `CAN1_STB` | GPIO2_B5 | 85 | Output | Low=Active | CAN1 standby |
| `CAM0_RST` | GPIO1_B0 | 40 | Output | Low=Reset | Road camera |
| `CAM1_RST` | GPIO1_B4 | 44 | Output | Low=Reset | Wide camera |
| `CAM2_RST` | GPIO2_C0 | 80 | Output | Low=Reset | Stereo pair |
| `CAM4_RST` | GPIO2_C4 | 84 | Output | Low=Reset | Telephoto |

---

## 7. UART Pin Differences: RK3588 vs RK3576

### RK3588 (Reference)

| UART | TX | RX | GPIO Bank | Device |
|------|----|----|-----------|--------|
| UART7 | GPIO4_B0 | GPIO4_B1 | GPIO4 (128+) | `/dev/ttyS7` |
| UART2 | GPIO4_B2 | GPIO4_B3 | GPIO4 (128+) | `/dev/ttyS2` |

### RK3576 (This Platform)

| UART | TX | RX | GPIO Bank | Device | Notes |
|------|----|----|-----------|--------|-------|
| **UART1** | **GPIO0_C1** | **GPIO0_C2** | **GPIO0 (0-31)** | **`/dev/ttyS1`** | **GPS - Different!** |
| UART0 | GPIO0_B7 | GPIO0_C0 | GPIO0 (0-31) | `/dev/ttyS0` | Debug - Same pins |

### Impact on Porting

```python
# RK3588 GPS HAL
GPS_PORT = '/dev/ttyS7'        # UART7 on GPIO4
GPS_GPIO_BANK = 4              # GPIO4 for power/reset

# RK3576 GPS HAL  
GPS_PORT = '/dev/ttyS1'        # UART1 on GPIO0
GPS_GPIO_BANK = 0              # GPIO0 for power/reset
```

---

## 8. GPS HAL Comparison

| Component | RK3588 | RK3576 | Notes |
|-----------|--------|--------|-------|
| **Module** | NEO-M8U | **ZED-F9P-04B** | RTK vs UDR |
| **UART** | ttyS7 | **ttyS1** | Different device |
| **GPIO Bank** | GPIO4 | **GPIO0** | Different pins |
| **Factory Baud** | 9600 | **38400** | Different default |
| **Operating Baud** | 115200 | 115200 | Same target |
| **Debug UART** | ttyS0 | ttyS0 | **Same - preserved** |
| **Corrections** | None | **EC25 NTRIP** | Cellular RTK |

---

## 9. WiFi/BLE (AP6275P SDIO)

**Module:** Ampak AP6275P (BCM43752)
**Interface:** SDIO 3.0 + UART (BT HCI)
**Driver:** `brcmfmac` (WiFi) + `btbcm` (BT)

| Function | GPIO | Direction | Notes |
|----------|------|-----------|-------|
| **WIFI_REG_ON** | GPIO0_C7 | Output | WiFi power enable |
| **WIFI_HOST_WAKE** | GPIO0_A0 | Input | WiFi → Host IRQ |
| **BT_REG_ON** | GPIO0_C6 | Output | BT power enable |
| **BT_WAKE** | GPIO0_C5 | Output | Host → BT wake |
| **BT_HOST_WAKE** | GPIO0_C4 | Input | BT → Host wake |
| **BT_UART_TX** | GPIO3_A0 (UART2) | Output | HCI TX |
| **BT_UART_RX** | GPIO3_A1 (UART2) | Input | HCI RX |
| **BT_UART_CTS** | GPIO3_A2 (UART2) | Input | Flow control |
| **BT_UART_RTS** | GPIO3_A3 (UART2) | Output | Flow control |

**Note:** Different from RK3588 which uses RTL8822CE (PCIe). See [WIFI_BLE_HARDWARE.md](WIFI_BLE_HARDWARE.md) for details.

---

## 10. Power Supply Notes

| Component | Voltage | Current | Notes |
|-----------|---------|---------|-------|
| RK3576 SoC | 3.3V/1.8V | - | Core logic |
| ZED-F9P | 3.3V | **~250mA peak** | Active antenna + LNA |
| OX03C10 | 1.8V/2.8V | ~200mA each | 3× for road/wide/tele |
| GC4653 | 1.8V/2.8V | ~150mA each | 2× for stereo |
| EC25 | 3.8V | ~500mA peak | 4G TX bursts |
| LSM6DS3 | 1.8V | ~1mA | IMU low power |

**Total 3.3V Budget:** ~1.5A with all peripherals active

---

## 11. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| CSI0-4 Mappings | ✅ Done | 5-camera array including telephoto |
| **UART1 (ZED-F9P)** | 🏗️ Design | GPIO0_C1/C2, 38400→115200 baud |
| UART0 (Debug) | ✅ Done | Preserved for field debugging |
| EC25 USB CDC | ✅ Done | 4G modem with NTRIP |
| I2C Bus Config | ✅ Done | Bus 0 for sensors, Bus 3/5 for camera/touch |
| GPIO Mappings | 🏗️ Design | GPIO0 for GPS, GPIO2 for CAN |
| CAN Nodes | ✅ Done | `can0`, `can1` via SocketCAN |
| PWM Fan | ✅ Done | GPIO0_B7 for cooling |
| Active Antenna Bias-T | 🏗️ Design | 3.3V LNA power |
| **WiFi/BLE (AP6275P)** | ✅ Rongpin BSP | SDIO + UART2, driver example available |

---

## 12. Document References

- [PIGEOND.md](../daemons/core/PIGEOND.md) - GPS daemon documentation
- [RK3576_PLATFORM.md](RK3576_PLATFORM.md) - 5-camera platform design
- [RK3576_UBUNTU_STANDARD.md](RK3576_UBUNTU_STANDARD.md) - Ubuntu BSP differences
- [WIFI_BLE_HARDWARE.md](WIFI_BLE_HARDWARE.md) - WiFi/BLE hardware comparison
