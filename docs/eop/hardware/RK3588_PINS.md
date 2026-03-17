# LubanCat RK3588 / LubanCat-5 Hardware Pin Interfaces

This document serves as the authoritative mapping for hardware-level software interactions on the RK3588 platform for the EOP project.

## 1. Camera MIPI Interfaces (CSI)
The system uses 4 CSI lanes via the Rockchip ISP (RKISP1).

| Camera | Sensor | Lens | Bus | Device Node | Notes |
|--------|--------|------|-----|-------------|-------|
| **Road** | OX03C10 | 8mm | CSI0 | `/dev/video0` | Main vision |
| **Wide** | OX03C10 | 1.7mm | CSI0 | `/dev/video1` | Peripheral vision |
| **Stereo Left** | GC4653 | 2.5mm | DPHY0 | `/dev/video22` | Master Frame Sync |
| **Stereo Right** | GC4653 | 2.5mm | DPHY1 | `/dev/video31` | Slave Frame Sync |

## 2. Serial Interfaces (UART)
High-speed serial for GNSS and RTK communication.

| Interface | Device | Speed | Purpose |
|-----------|--------|-------|---------|
| **UART7** | `/dev/ttyS7` | 115200 | U-blox NEO-M8U (GPS/UDR) |
| **UART2** | `/dev/ttyS2` | 115200 | RTK Correction (Optional) |

**Note:** For RK3576 (Premium platform), see [RK3576_PINS.md](RK3576_PINS.md) which uses:
- **UART1** (`/dev/ttyS1` on GPIO0) for ZED-F9P-04B RTK GPS
- **UART0** preserved for debug console
- EC25 4G modem (USB) for NTRIP corrections

## 3. I2C Bus Mapping
| Bus | Address | Sensor | Function |
|-----|---------|--------|----------|
| **I2C0** | `0x6A` | LSM6DS3 | IMU (Accel/Gyro) |
| **I2C0** | `0x30` | MMC5603NJ | Magnetometer |
| **I2C0** | `0x51` | BM8563 | RTC (Time Sync) |
| **I2C3** | (Config) | OX03C10 | Road Camera Controller |
| **I2C4** | (Config) | OX03C10 | Wide Camera Controller |

## 4. Critical GPIO Assignments
Follows the LubanCat-5 physical mapping.

| Pin Name | RK3588 GPIO | Physical Pin | Logic |
|----------|-------------|--------------|-------|
| `IMU_INT` | `GPIO0_D3` | Pin 27 | IRQ (Rising Edge) |
| `GNSS_PWR_EN` | `GPIO1_C4` | Pin 52 | High = On |
| `UBLOX_RST_N` | `GPIO0_D6` | Pin 30 | Low = Reset |
| `UBLOX_SAFEBOOT_N` | `GPIO0_D5` | Pin 29 | High = Normal |
| `CAM0_PWR_EN` | `GPIO3_B2` | Pin 106 | High = On |
| `CAM0_RST_N` | `GPIO3_B3` | Pin 107 | Low = Reset |

## 5. CAN Controller Interfaces
Managed via the `SocketD` bridge.

## 6. WiFi/BLE (RTL8822CE PCIe)

**Module:** Realtek RTL8822CE
**Interface:** PCIe 1.1 x1
**Driver:** `rtw88_8822ce` (WiFi) + `btrtl` (BT)

| Function | GPIO | Notes |
|----------|------|-------|
| PCIe Reset | GPIO3_D1 | Active high |
| WLAN_EN | GPIO0_C4 | Power enable |
| BT_EN | GPIO0_C5 | BT power enable |

**Note:** RK3576 uses AP6275P (SDIO) instead. See [WIFI_BLE_HARDWARE.md](WIFI_BLE_HARDWARE.md) for details.

## 7. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| CSI Mappings | ✅ Done | Matches `hardware.py` camera defaults. |
| UART7 GPS | ✅ Done | Verified with `pigeond` driver. |
| I2C Bus Config | ✅ Done | Bus 6/0 for sensors verified. |
| GPIO Mappings | ✅ Done | Matches `LSM6DS3` and `GNSS` drivers. |
| CAN Nodes | ✅ Done | `can0`, `can1` active in `socketd`. |
| PWM Fan | ✅ Done | PWM0_CH0 active in `hardwared`. |
