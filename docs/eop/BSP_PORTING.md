# BSP Porting Report — EOP10

> **Generated:** 2026-03-18
> **Source:** `Y:/Qfiles/02_Database_Files` (LubanCat BSP + RPDZKJ RK3576 + Quectel modules)
> **Purpose:** Document what proven code was found, what was ported, and what is available for future use.

---

## Database Sweep Summary

| Source | Archive | Contents | Portability |
|--------|---------|----------|-------------|
| LubanCat BSP | `ebf_module_gps_neo_6m_20211020.zip` | C GPS driver + nmealib-0.5.3 | ✅ NMEA patterns ported |
| LubanCat BSP | `EmbedFireBeidouGPS_ATGM332D_20240926.zip` | BeiDou GPS driver + nmealib | ✅ Same nmealib confirmed |
| LubanCat BSP | `EmbedFire[IMX415Camera]Module.zip` | Schematic PDFs only | ❌ Hardware ref only |
| LubanCat BSP | `lubancat_ai_manual_code_20250918.zip` | Full RKNN Python inference examples | ✅ Pattern confirmed |
| RPDZKJ RongPin | `RP-RK3576-B_V12 Schematic Diagram.pdf` | RK3576 board hardware ref | ✅ GPS/UART pins identified |
| RPDZKJ RongPin | Linux SDK (8.4 GB) | Full RK3576 kernel + drivers | ⏳ Not extracted (size) |
| RPDZKJ RongPin | `RKWIFIBT_APP_V1.1.7z` | WiFi C library API | ✅ API documented (7z) |
| Quectel | LG290P datasheet | RTK GNSS module specs | ✅ RTK HAL created |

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

**Portability assessment:** The library targets Rockchip Linux (both RK3588 and RK3576 share the same WiFi chipsets — RTL8821CE/RTL8822CE/RTL8852BE). A Python wrapper could replace the current Wi-Fi management in EOP10 if needed.

---

## 4. Camera Sensors

### 4.1 IMX415 (Wide + Stereo)

**Source:** `EmbedFire[IMX415Camera]Module.zip` — hardware schematic PDFs only, no driver source.

**Status:** No driver code to port. Rockchip upstream kernel includes IMX415 support via MIPI CSI2 + ISP. EOP10's `v4l2d` handles capture at the V4L2 level — no HAL changes needed.

### 4.2 GC4653 (Stereo Cameras)

**Source:** LubanCat BSP documentation (not in extracted zips).

**Status:** GC4653 driver is in the Rockchip Linux kernel tree. Same approach — V4L2 capture handles it transparently.

---

## 5. What Remains Available (Not Yet Ported)

| Item | Source | Effort | Priority |
|------|--------|--------|----------|
| WiFi management Python wrapper | `librkwifibt.so` C API | Medium | Low |
| RK3576 kernel camera tuning (ISP3.0) | RPDZKJ Linux SDK | High | Medium |
| LG290P NMEA config commands | Quectel AT commands | Low | Low |
| UBX-CFG-RST (GPS cold start) | NEO-6M datasheet | Low | Low |

---

## 6. Files Changed / Created

| File | Action | Reason |
|------|--------|--------|
| [`common/hardware/rk3588/gps.py`](../../common/hardware/rk3588/gps.py) | Modified | Full GGA+RMC+GSA+GSV NMEA parsing |
| [`common/hardware/rk3576/gps.py`](../../common/hardware/rk3576/gps.py) | **Created** | RTK GPS HAL for Quectel LG290P |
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
