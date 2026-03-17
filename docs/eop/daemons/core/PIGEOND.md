# Design Document: PIGEOND (GPS Service)

## 1. Objective

PigeonD is the specialized GNSS driver for the U-blox GPS modules. It provides high-precision position data with RTK corrections for lane-level accuracy on RK3576, and dead-reckoning-enhanced position data on RK3588.

## 2. Hardware Variants

| Platform | Module | Accuracy | Key Feature | Use Case |
|----------|--------|----------|-------------|----------|
| **RK3588** | NEO-M8U | ~1.5m | UDR (Dead Reckoning) | Tunnel continuity |
| **RK3576** | ZED-F9P-04B | **~2cm (RTK)** | RTK/PPP-RTK | Lane-level positioning |

## 3. Technical Architecture

### 3.1 RK3588: NEO-M8U (UDR Mode)

*   **Untethered Dead Reckoning (UDR):** Configures the module to output `NAV-HNR` messages at 10Hz, providing low-latency position and attitude data.
*   **Sensor Fusion:** Enables `ESF-STATUS` monitoring to track the health of the internal M8U IMU fusion engine.
*   **Tunnel Navigation:** Maintains position for ~30 seconds during GPS signal loss (tunnels, parking garages).
*   **Time Sync:** Synchronizes vehicle time with GNSS time once a sub-microsecond fix is obtained.

### 3.2 RK3576: ZED-F9P-04B (RTK Mode)

*   **RTK Positioning:** Receives RTCM corrections via EC25 4G modem NTRIP client for centimeter-level accuracy.
*   **Dual-Band GNSS:** Tracks GPS L1/L2, GLONASS L1/L2, Galileo E1/E5b, BeiDou B1/B2 for superior multipath rejection.
*   **High-Precision Messages:** Enables `NAV-HPPOSLLH` and `NAV-RELPOSNED` for RTK solution monitoring.
*   **Update Rate:** 10 Hz standard, up to 20 Hz with reduced constellations.
*   **Correction Sources:** NTRIP over cellular (EC25), local base station (optional).

## 4. Protocol Management

### 4.1 Baud Rate Strategy

```
NEO-M8U (RK3588):
  9600 (factory) → 115200 (operating)

ZED-F9P (RK3576):
  38400 (factory) → 115200 (operating)
```

Both modules require **dynamic baud rate negotiation**:
1. Open at factory default baud
2. Send UBX-CFG-PRT to configure target baud
3. Reopen at target baud
4. All subsequent communication at operating baud

### 4.2 A-GPS / AssistNow

*   Injects **AssistNow** orbital data via EC25 cellular or WiFi to reduce Cold Start TTFF from minutes to seconds.
*   ZED-F9P additionally supports AssistNow Autonomous for faster warm starts.

### 4.3 Almanac Management

Periodically saves the satellite almanac to persistent storage and restores it at boot for faster TTFF.

## 5. UART Interface

### 5.1 RK3588 Pinout

| Interface | Device | GPIO | Speed | Purpose |
|-----------|--------|------|-------|---------|
| UART7 | `/dev/ttyS7` | GPIO4 | 115200 | NEO-M8U GPS |
| UART2 | `/dev/ttyS2` | GPIO4 | 115200 | RTK correction (optional) |

### 5.2 RK3576 Pinout

| Interface | Device | GPIO | Speed | Purpose |
|-----------|--------|------|-------|---------|
| UART1 | `/dev/ttyS1` | **GPIO0_C1/C2** | 115200 | **ZED-F9P GPS** |
| UART0 | `/dev/ttyS0` | GPIO0_B7/C0 | 1500000 | **Debug console** (preserved) |
| USB | `/dev/ttyUSB*` | - | - | EC25 modem (NTRIP) |

**Important:** RK3576 uses **different GPIO bank** for UART1 (GPIO0 vs GPIO4 on RK3588).

## 6. RTK Correction Flow (RK3576)

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   NTRIP Caster  │────►│   EC25 Modem    │────►│   RK3576        │
│  (Internet/4G)  │     │  (USB CDC)      │     │  NTRIP Client   │
└─────────────────┘     └─────────────────┘     └────────┬────────┘
                                                         │
                              ┌──────────────────────────┘
                              │ RTCM 3.x corrections
                              ▼
                    ┌─────────────────┐
                    │   UART1 (ttyS1) │
                    │  115200 baud    │
                    └────────┬────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │   ZED-F9P-04B   │
                    │  RTK Solution   │
                    │   2cm accuracy  │
                    └─────────────────┘
```

## 7. File & Class Management

| Platform | Daemon | Class | HAL Interface |
|----------|--------|-------|---------------|
| RK3588 | `system/ubloxd/pigeond.py` | `PigeonD` | `common/hardware/rk3588/gps.py` |
| RK3576 | `system/ubloxd/pigeond.py` | `PigeonD` | `common/hardware/rk3576/gps.py` |

## 8. EOP Parameters

```cpp
// GPS/RTK Parameters (common/params_keys.h)

// Platform selection (auto-detected)
{"EOPGPSModule", {PERSISTENT, STRING, "auto"}},  // auto/zedf9p/neom8u

// RTK Configuration (RK3576)
{"EOPRTKEnabled", {PERSISTENT, BOOL, "1"}},           // Enable RTK
{"EOPRTKMode", {PERSISTENT, STRING, "rover"}},        // rover/base
{"EOPNTRIPEnabled", {PERSISTENT, BOOL, "1"}},         // NTRIP client
{"EOPNTRIPCaster", {PERSISTENT, STRING, ""}},         // rtk2go.com
{"EOPNTRIPPort", {PERSISTENT, INT, "2101"}},
{"EOPNTRIPMount", {PERSISTENT, STRING, ""}},          // Mountpoint
{"EOPNTRIPUser", {PERSISTENT, STRING, ""}},
{"EOPNTRIPPass", {PERSISTENT, STRING, ""}},
{"EOPRTKTimeout", {PERSISTENT, INT, "10"}},           // RTCM timeout (sec)

// UDR Configuration (RK3588)
{"EOPUDREnabled", {PERSISTENT, BOOL, "1"}},           // Enable dead reckoning
{"EOPUDRTimeout", {PERSISTENT, INT, "30"}},           // DR timeout (sec)

// Common GPS parameters
{"EOPGPSUpdateRate", {PERSISTENT, INT, "10"}},        // 10 Hz
{"EOPGPSMinAccuracy", {PERSISTENT, FLOAT, "5.0"}},    // Required accuracy (m)
{"EOPGPSTimeSync", {PERSISTENT, BOOL, "1"}},          // Sync system time
```

## 9. Tracking Status

### RK3588 (NEO-M8U)

| Requirement | Status | Note |
|-------------|--------|------|
| HNR (10Hz) | ✅ Done | High-rate navigation configured. |
| Sensor Fusion | ✅ Done | `ESF-STATUS` monitoring enabled. |
| UDR (Dead Reckoning) | ✅ Done | 30-second tunnel bridge. |
| Time Sync | ⚠️ Partial | A-GPS time injection; system time sync pending. |
| Baud Rate (115.2k) | ✅ Done | Dynamic negotiation implemented. |
| AssistNow | ✅ Done | Orbital data injection. |
| Almanac Management | ✅ Done | Periodic persistence and restoration. |
| Hardware Reset | ✅ Done | GPIO-based power and reset management. |

### RK3576 (ZED-F9P)

| Requirement | Status | Note |
|-------------|--------|------|
| RTK Fixed Mode | 🏗️ Design | 2cm accuracy with corrections. |
| NTRIP Client | 🏗️ Design | EC25 integration for RTCM. |
| Dual-Band GNSS | 🏗️ Design | L1/L2 + E1/E5b + B1/B2. |
| High-Precision Messages | 🏗️ Design | NAV-HPPOSLLH, NAV-RELPOSNED. |
| Baud Negotiation (38400→115200) | 🏗️ Design | ZED-F9P specific. |
| Active Antenna Bias-T | 🏗️ Design | 3.3V antenna power. |
| USB-to-UART Preservation | ✅ Done | UART0 kept for debug. |

## 10. NEO-M8U vs ZED-F9P Comparison

| Feature | NEO-M8U (RK3588) | ZED-F9P (RK3576) | ADAS Impact |
|---------|------------------|------------------|-------------|
| **Accuracy** | ~1.5m | **~0.02m (RTK)** | ✅ Lane-level positioning |
| **Tunnel/DR** | ✅ 30s UDR | ❌ No DR | ⚠️ Use vision backup |
| **Urban Canyon** | ⚠️ 3-5m error | ✅ Sub-meter | ✅ RTK wins |
| **Heading** | ~3° (gyro) | ~0.3° (dual-ant) | ✅ Better lane keeping |
| **Update Rate** | 10 Hz | **Up to 20 Hz** | ✅ Faster response |
| **Constellations** | GPS+GLONASS+GAL | **GPS+GLO+GAL+BDS (dual-band)** | ✅ More satellites |
| **Corrections** | SBAS (free) | **RTCM/SPARTN (cm-level)** | ⚠️ Requires NTRIP |
| **Power** | ~100mA | **~250mA** | ⚠️ Higher consumption |
| **Antenna** | Passive OK | **Active mandatory** | ⚠️ BOM cost |
| **Cost** | ~$25 | **~$150** | ⚠️ 6× higher |

## 11. Recommendations

### Use ZED-F9P (RK3576) if:
- Lane-keeping accuracy is critical (ALCC performance)
- Urban driving with multipath challenges
- HD map integration planned
- Cellular coverage reliable (EC25 ensures NTRIP)

### Keep NEO-M8U (RK3588) if:
- Tunnel-heavy routes common
- Budget constrained
- Basic L2 sufficient
- No cellular infrastructure

### Hybrid Approach (Future):
- ZED-F9P for RTK accuracy
- Separate LSM6DS3 IMU for DR backup in tunnels
- EKF fusion in `locationd`
