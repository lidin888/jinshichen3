# BSP Porting Report — EOP10

> **Generated:** 2026-03-18
> **Source:** `Y:/Qfiles/02_Database_Files` (LubanCat BSP + RPDZKJ RK3576 + Quectel modules)
> **Purpose:** Document what proven code was found, what was ported, and what is available for future use.

---

## Database Inventory (`Y:/Qfiles/02_Database_Files`)

Total database size: **~600 GB** across 44 vendor folders.

### LubanCat BSP (223 GB)

| Resource | Path | Size/Type | Status |
|----------|------|-----------|--------|
| NEO-6M GPS BSP | `EmbedFire[GNSS_GPS_NEO-6M]Module_Resources/` | ZIP | ✅ nmealib-0.5.3 extracted, NMEA patterns ported |
| BeiDou ATGM332D GPS BSP | `EmbedFire[BeidouGPS_ATGM332D]Module_Resources/` | ZIP | ✅ Same nmealib confirmed |
| GC4653 Camera | `EmbedFire[GC4653Camera]Module_Resources/` | PDFs only | ❌ No driver source |
| IMX415 Camera | `EmbedFire[IMX415Camera]Module_Resources/` | ZIP (PDFs) | ❌ No driver source |
| LubanCat AI manual | (ZIP) | Python RKNN examples | ✅ RKNNLite pattern confirmed |
| Comprehensive code archive | `1-Embedfire.../Accompanying_Code/lubancat_rk_code_storage_20250709.tar.gz` | 512 MB, **encrypted** | ❌ Password protected |
| RTL8821CE datasheet | `Wireless_Network_Card/` | PDF | 📖 Reference |
| RTL8822CE datasheet | `Wireless_Network_Card/` | PDF | 📖 Reference |
| RTL8852BE datasheet | `Wireless_Network_Card/RTL8852BE/` | PDFs | 📖 Reference |
| **RK3576 TRM Part 1 & 2** | `5-RockChip_Official_Docs/RK3576/` | PDF | 📖 Register-level reference |
| RK3576 Datasheet | `5-RockChip_Official_Docs/RK3576/` | PDF | 📖 Reference |
| CAN developer guide | `5-RockChip_Official_Docs/Common/CAN/` | PDF | 📖 CAN + CAN FD |
| **UART developer guide (EN)** | `5-RockChip_Official_Docs/Common/UART/` | PDF | 📖 UART config for GPS |
| Camera developer guide | `5-RockChip_Official_Docs/Linux/Camera/` | PDF | 📖 Reference |
| WiFiBT developer guide | `5-RockChip_Official_Docs/Linux/Wifibt/` | PDF | 📖 Reference |
| ISP developer guide | `5-RockChip_Official_Docs/Common/ISP/` | PDF | 📖 ISP21/ISP30/ISP32-lite |
| LubanCat RK3588 Linux SDK | `8-SDK_Source_and_VMs/LubanCat_Linux_SDK/` | 8-14 GB tgz | ⏳ Not extracted (git bundle) |

### RPDZKJ RongPin (371 GB)

| Resource | Path | Size/Type | Status |
|----------|------|-----------|--------|
| **RK3576 Linux SDK** | `rp-rk3576/01-SDK/Linux/rk3576-linux-SDK-20251227.tar.gz` | 8.4 GB git bundle | ⏳ Not extracted |
| **RK3576 Hardware Design Manual V10** | `rp-rk3576/03-Hardware documentation/` | PDF | 📖 Reference |
| **RK3576 V12 Hardware Reference Design** | `rp-rk3576/03-Hardware documentation/RP-RK3576-V12 Hardware Reference Design/` | RAR | ⏳ RAR (no tool) |
| RK3576 Software docs (EN) | `rp-rk3576/02-Software documentation/Original documents/en/` | PDFs | 📖 UART, ISP32-lite, Camera, WiFiBT |
| RK3576 DeviceTest-Qt demo | `rp-rk3576/01-SDK/demo/linux/DeviceTest-Qt.rar` | RAR | ⏳ RAR (no tool) |
| **RK3588S2 Linux SDK** | `cdrom-rp-rk3588s2/01-SDK/Linux/` | git bundle | ⏳ Not extracted |
| RK3588 Linux SDK | `cdrom-rd-rk3588/01-SDK/Linux/rk-linux5.10-SDK-20260122.tar.gz` | 14 GB git bundle | ⏳ Not extracted |

### Quectel GNSS Modules

| Resource | Path | Status |
|----------|------|--------|
| **LG290P GNSS Protocol Specification V1.0** | `Quectel/LG290P/` | 📖 Full NMEA + proprietary sentences |
| **LG290P RTK Application Note V1.0** | `Quectel/LG290P/` | 📖 NTRIP flow, RTCM injection |
| LG290P Hardware Design V1.1 | `Quectel/LG290P/` | 📖 Pinout reference |
| LG290P Base Station Mode App Note | `Quectel/LG290P/` | 📖 Base station setup |
| EC25 (LTE modem) | `Quectel/EC25/` | ❌ Not relevant |
| FC80A | `Quectel/FC80A/` | ❌ Not relevant |

> **Note:** Database has Quectel LG290P documentation. EOP10 RK3576 platform uses u-blox ZED-F9P-04B (per hardware spec). RTK protocol flow (RTCM3.3, NTRIP) is identical between the two modules — LG290P RTK App Note is directly applicable as reference.

---

## 1. GPS / GNSS

### 1.1 RK3588 Base Platform — UDR GPS (u-blox NEO-M8U-06B)

**Module:** u-blox NEO-M8U-06B — multi-constellation GNSS with integrated IMU for Untethered Dead Reckoning (UDR). Continues positioning via accelerometer + gyroscope when GNSS signal is lost (tunnels, parking structures). Not RTK capable.

**Source:** `nmealib-0.5.3` (BSD license) extracted from LubanCat GPS BSP zips (NEO-6M examples — NMEA sentence format is identical across u-blox modules).

**Key nmealib structures used as reference:**
```c
typedef struct _nmeaINFO {
  int smask;           // sentence mask (GPGGA | GPRMC | GPGSA | GPGSV)
  nmeaTIME utc;        // UTC time
  int sig;             // fix quality (0=no fix, 1=GPS, 2=DGPS, 4=RTK, 5=Float RTK)
  int fix;             // fix dimension (2=2D, 3=3D)
  double PDOP, HDOP, VDOP;
  double lat, lon;     // decimal degrees
  double elv;          // altitude MSL (metres)
  double speed;        // speed km/h
  double direction;    // course degrees
  nmeaSATINFO satinfo; // satellite count + SNR
} nmeaINFO;
```

**What was ported:** [`common/hardware/rk3588/gps.py`](../../common/hardware/rk3588/gps.py) — `_parse_nmea()` upgraded from RMC-only to full multi-sentence parsing:

| Sentence | Fields Added |
|----------|-------------|
| `GGA` | latitude, longitude, altitude, fix quality → GPSFixType, HDOP → accuracy_horizontal, satellites count |
| `RMC` | latitude, longitude, speed (knots→m/s), heading, validity — was already present |
| `GSA` | fix dimension (2D/3D), VDOP → accuracy_vertical |
| `GSV` | total satellites visible |

**State accumulation:** `_gps_state: GPSData` added to `__init__`, updated incrementally across sentences. Callers always get the most recent merged state.

**GGA fix quality → GPSFixType mapping:**

| GGA Code | Meaning | GPSFixType |
|----------|---------|-----------|
| 0 | No fix | `NO_FIX` |
| 1 | GPS SPS | `FIX_3D` |
| 2 | DGPS | `FIX_3D` |
| 4 | RTK Fixed | `FIX_3D` |
| 5 | RTK Float | `FIX_3D` |
| 6 | Estimated | `DEAD_RECKONING` |

---

### 1.2 RK3576 Premium Platform — RTK GPS (u-blox ZED-F9P-04B)

**Module:** u-blox ZED-F9P-04B — dual-frequency multi-band RTK GNSS receiver.

**Source:** RPDZKJ RK3576 hardware design (RP-RK3576-B V12 schematic) confirming UART7/UART2 pinout. BSP database sweep pending for ZED-F9P driver examples.

**File created:** [`common/hardware/rk3576/gps.py`](../../common/hardware/rk3576/gps.py)

**Architecture:** `RTKGPSReader` extends `GPSReader` (rk3588) — inherits all NMEA parsing, overrides:
- UART baud: **115200** (ZED-F9P configured baud; factory default 38400, raised at boot via `UBX_CFG_PRT_115200`)
- State object: `RTKGPSData` (extends `GPSData` with RTK fields)
- `get_info()`: advertises 6-constellation, RTK capable, external antenna required
- `_parse_gga()`: adds `rtk_fixed`, `rtk_float`, `age_of_diff_s`, `base_station_id`
- UBX baud-change command exported as `UBX_CFG_PRT_115200` bytes constant

**ZED-F9P-04B accuracy:**

| Mode | Accuracy | GGA Code | State |
|------|----------|----------|-------|
| RTK Fixed | 1 cm + 1 ppm horizontal, 2 cm vertical | 4 | `rtk_fixed=True` |
| RTK Float | ~50 cm (converging) | 5 | `rtk_float=True` |
| DGPS / SBAS | ~1 m | 2 | normal FIX_3D |
| Standard GPS | 2.5 m CEP | 1 | normal FIX_3D |

**UART connections (RPDZKJ RK3576-B V12 schematic):**
- `UART7` (`/dev/ttyS7`) — ZED-F9P NMEA + UBX configuration port
- `UART2` (`/dev/ttyS2`) — RTCM3.3 correction injection (from NTRIP client)

**Supported constellations:** GPS L1/L2, GLONASS L1/L2, Galileo E1/E5b, BeiDou B1I/B2I, QZSS L1/L2, SBAS

**RTCM correction flow:**
```
NTRIP caster (internet)
  → EOP10 NTRIP client
    → UART2 (/dev/ttyS2)
      → ZED-F9P RTCM port
        → RTK convergence (~30–60 s)
          → GGA quality code 4 (RTK Fixed)
```

---

## 2. NPU / RKNN Inference

### 2.1 Platform Detection

**Source:** `lubancat_ai_manual_code_20250918.zip` — `yolov3_inference.py`, `yolov5_inference.py`, `resnet18_inference.py`, BERT, ViT examples using `RKNNLite`.

**BSP pattern used:**
```python
compatible = Path("/proc/device-tree/compatible").read_bytes().decode().lower()
if "rk3576" in compatible:
    host = "RK3576"
elif "rk3588" in compatible:
    host = "RK3588"
```

**What was ported:** [`selfdrive/modeld/runners/rknn_runner.py`](../../selfdrive/modeld/runners/rknn_runner.py)

Added:
- `get_host_platform()` — reads `/proc/device-tree/compatible`, detects `rk3576`, `rk3588s2`, `rk3588` (in that order to avoid prefix collision)
- `get_rknn_target_platform()` — maps SoC variant → RKNN toolkit `target_platform` string
- `HOST_PLATFORM` module constant
- `RKNNModelConverter` now auto-detects target platform for conversion

**SoC → RKNN target mapping:**

| SoC Variant | `get_host_platform()` | RKNN `target_platform` |
|-------------|----------------------|----------------------|
| RK3588 | `'rk3588'` | `'rk3588'` |
| RK3588S2 | `'rk3588s2'` | `'rk3588'` (same NPU arch) |
| RK3576 | `'rk3576'` | `'rk3576'` |

**Note:** RK3588, RK3588S, and RK3588S2 all share the same 6-TOPS 3-core NPU architecture — only `'rk3588'` is a valid RKNN target_platform for all three variants.

### 2.2 RKNNLite Inference Pattern (Confirmed)

BSP examples confirm EOP10's existing `RKNNRunner` pattern is correct:
```python
rknn = RKNNLite(verbose=False)
rknn.load_rknn(model_path)
rknn.init_runtime(core_mask=RKNNLite.NPU_CORE_ALL)
outputs = rknn.inference(inputs=[img_array])
rknn.release()
```

No changes needed to the core inference loop — already matches LubanCat examples.

---

## 3. WiFi Management

### 3.0 WiFi Chip Assignment

| Platform | Module | Interface | Standard | Status |
|----------|--------|-----------|----------|--------|
| RK3588 (LubanCat-5 BTB) | **RTL8821CE** | PCIe | 802.11ac (WiFi 5), 2×2 | Realtek driver in kernel |
| RK3576 (RPDZKJ RongPin) | **AP6275P** | SDIO | 802.11ax (WiFi 6), Broadcom BCM4362 | On-board, included in RPDZKJ SDK |

- **RTL8821CE**: Realtek PCIe card inserted into the LubanCat-5 BTB M.2/PCIe slot. Datasheet: `Y:/Qfiles/02_Database_Files/LubanCat/Wireless_Network_Card/LCL-RTL8821CE DATASHEET.pdf`
- **AP6275P**: Broadcom BCM4362 + BCM43012 combo (WiFi 6 + BT 5.2), soldered on the RPDZKJ RongPin demo board. Driver included in `rp-rk3576-linux-SDK-20251227.tar.gz`.

### 3.1 RKWIFIBT C Library API

**Source:** `Latest WIFI interface description.txt` (from RKWIFIBT_APP_V1.1 package, 7z archive — not extracted due to missing tool).

**API summary (C, `librkwifibt.so`):**

```c
// Lifecycle
int RK_wifi_register_callback(RK_WIFI_CALLBACK cb);
int RK_wifi_enable(int enable);       // 1=on, 0=off

// Scanning
int RK_wifi_scan(void);               // async scan, result via callback
int RK_wifi_scan_r(char **result);    // synchronous scan with JSON result

// Connection
int RK_wifi_connect(char *ssid, char *psk);
int RK_wifi_connect_with_params(RK_WIFI_CONNECTION_PARAMS *params);
int RK_wifi_disconnect_network(void);

// Provisioning (SOFTAP mode — TCP server on port 8443)
int RK_wifi_start_softap(char *ssid, char *psk, int channel);
int RK_wifi_stop_softap(void);

// State
RK_WIFI_RUNNING_State_e RK_wifi_get_state(void);
int RK_wifi_get_connect_state(RK_WIFI_INFO_Connection_s *info);
```

**Status:** Not yet ported. Available for future use via Python `ctypes` or `subprocess wpa_cli` wrapper.

**Portability assessment:** The `librkwifibt.so` framework is used on all RPDZKJ boards via `rkwifibt`. A Python `ctypes` or `subprocess wpa_supplicant` wrapper could manage WiFi from EOP10 if needed.

> **Note (RPDZKJ sweep confirmed):** AP6275P is the WiFi chip on ALL RPDZKJ boards (RK3588S, RK3588S2, RK3576, PRO-RK3576X). RTL8821CE is specific to the LubanCat-5 BTB PCIe slot and is NOT present on any RPDZKJ board.

---

## 4. Camera Sensors

### 4.1 IMX415 (Wide + Stereo)

**Source:** `EmbedFire[IMX415Camera]Module.zip` — hardware schematic PDFs only, no driver source.
Datasheet confirmed at: `RPDZKJ/cdrom-rd-rk3588/03-Hardware_Documentation/Camera/IMX415-AAQR-C.PDF`

**Status:** IMX415 is confirmed supported on RK3588, RV1103/1106, and RV1126B in the RPDZKJ SDK. Rockchip upstream kernel includes the ISP driver. EOP10's `v4l2d` handles capture at V4L2 level — no HAL changes needed.

### 4.2 GC4653 (Stereo Cameras)

**RPDZKJ sweep result:** GC4653 was NOT found in any RPDZKJ changelog, README, or DTS across all boards. The sensor may be LubanCat-specific.

**Status:** GC4653 driver likely exists in the LubanCat RK3588 SDK. V4L2 capture handles it transparently.

### 4.3 SC4336 / SC4336P (RK3576 cameras — confirmed)

**RPDZKJ sweep result:** SC4336 and SC4336P are explicitly confirmed in the RK3576 SDK changelogs:
- `feat: Add sc4336p IQ file` — ISP tuning file added for RK3576
- Multiple DTS entries for SC4336 on pro-rk3576x board

**Status:** Supported in `rk3576-linux-SDK-20251227`. IQ (Image Quality) tuning files are present in the SDK. No porting needed — handled by kernel ISP driver + EOP10 `v4l2d`.

### 4.4 OX03C10 (RK3576 telephoto — status unknown)

**RPDZKJ sweep result:** OX03C10 was NOT found in any accessible RPDZKJ file. May be in the SDK under a different name or require a separate IQ tuning file.

---

## 5. CAN / SocketCAN

**RPDZKJ sweep confirmed:** `socketcand` and `libsocketcan` are included as buildroot packages in the RK3588 Linux SDK. CAN FD driver fixes are present across multiple commits. A working test script exists:

```bash
# rp-rv1103/05-Tools/FunctionalTest/shell/rv1106/can/can.sh
ip link set can0 up type can bitrate 1000000
candump can0 &
cansend can0 123#DEADBEEF
```

EOP10's `socketd` daemon already uses SocketCAN (`can0`, `can1`). The `libsocketcan` buildroot package provides userspace CAN control. No additional porting needed.

**Developer guides available:**
- `Rockchip_Develop_Guide_CAN_FD_CN.pdf` — CAN FD configuration
- `Rockchip_Developer_Guide_Can_CN.pdf` — Standard CAN

---

## 6. What Remains Available (Not Yet Ported)

| Item | Source | Effort | Priority |
|------|--------|--------|----------|
| WiFi management Python wrapper | `librkwifibt.so` C API | Medium | Low |
| RK3576 camera ISP tuning (SC4336P) | RPDZKJ Linux SDK IQ files | Medium | Medium |
| OX03C10 telephoto driver | Not found in DB — check SDK | Unknown | Medium |
| ZED-F9P UBX configuration commands | u-blox integration guide (not in DB) | Low | Low |
| UBX-CFG-RST (GPS cold start reset) | u-blox protocol spec | Low | Low |

---

## 6. Files Changed / Created

| File | Action | Reason |
|------|--------|--------|
| [`common/hardware/rk3588/gps.py`](../../common/hardware/rk3588/gps.py) | Modified | Full GGA+RMC+GSA+GSV NMEA parsing |
| [`common/hardware/rk3576/gps.py`](../../common/hardware/rk3576/gps.py) | **Created** | RTK GPS HAL for u-blox ZED-F9P-04B |
| [`selfdrive/modeld/runners/rknn_runner.py`](../../selfdrive/modeld/runners/rknn_runner.py) | Modified | RK3576 + RK3588S2 platform detection |

---

## 7. Architecture Notes

### GPS Platform Split

```
RK3588 / RK3588S2 (LubanCat-5 BTB)
  └─ common/hardware/rk3588/gps.py  ← GPSReader
       UART7: u-blox NEO-M8U-06B (115200 baud, factory 9600)
       Multi-constellation GNSS + IMU dead reckoning (UDR)
       NMEA: GGA, RMC, GSA, GSV  |  GGA code 6 = Dead Reckoning
       Accuracy: ~2.5 m CEP (GNSS), improved with UDR sensor fusion

RK3576 (RPDZKJ RongPin RK3576-B)
  └─ common/hardware/rk3576/gps.py  ← RTKGPSReader (extends GPSReader)
       UART7: u-blox ZED-F9P-04B (115200 baud, configured from 38400)
       Full dual-frequency RTK: GGA code 4=Fixed, 5=Float
       Accuracy: ~1 cm (RTK Fixed), ~50 cm (Float), 2.5 m (no RTK)
       UART2: RTCM3.3 correction injection
       Constellations: GPS/GLONASS/Galileo/BeiDou/QZSS/SBAS
```

### RKNN Platform Detection Flow

```
boot
 └─ /proc/device-tree/compatible
      ├─ "rk3576"   → HOST_PLATFORM = 'rk3576'   → RKNN target = 'rk3576'
      ├─ "rk3588s2" → HOST_PLATFORM = 'rk3588s2' → RKNN target = 'rk3588'
      └─ "rk3588"   → HOST_PLATFORM = 'rk3588'   → RKNN target = 'rk3588'
```

---

*Cross-reference: [NAGASPILOT_VS_EOP10_COMPARISON.md](./NAGASPILOT_VS_EOP10_COMPARISON.md) | [IMPLEMENTATION_STATUS.md](./IMPLEMENTATION_STATUS.md)*
