# RK3576 GPS Migration: NEO-M8U to ZED-F9P-04B RTK

> **Date:** 2026-03-17  
> **Scope:** RK3576 Premium Platform  
> **Change:** GPS module upgrade from NEO-M8U to ZED-F9P-04B RTK

---

## Executive Summary

This document summarizes the GPS subsystem changes for the RK3576 platform, migrating from the **NEO-M8U** (dead reckoning, ~1.5m accuracy) to the **ZED-F9P-04B** (RTK, ~2cm accuracy).

| Aspect | NEO-M8U (RK3588) | ZED-F9P (RK3576) | Change |
|--------|------------------|------------------|--------|
| **Accuracy** | ~1.5m | **~0.02m (RTK)** | ✅ 75× better |
| **UART** | `/dev/ttyS7` (GPIO4) | **`/dev/ttyS1` (GPIO0)** | ⚠️ Different pins |
| **Factory Baud** | 9600 | **38400** | ⚠️ Code change |
| **Corrections** | SBAS (free) | **NTRIP via EC25** | 📶 Cellular required |
| **Debug Console** | UART0 | **UART0 (preserved)** | ✅ Same |
| **Power** | ~100mA | **~250mA** | ⚠️ +150mA |

---

## Updated Documents

The following EOP design documents have been updated to reflect the ZED-F9P implementation:

| Document | Changes | Status |
|----------|---------|--------|
| [PIGEOND.md](../daemons/core/PIGEOND.md) | Complete rewrite: Added ZED-F9P architecture, RTK flow, baud negotiation, parameter updates | ✅ Updated |
| [RK3576_PINS.md](RK3576_PINS.md) | **NEW:** Complete pinout for RK3576 including ZED-F9P on UART1 (GPIO0), EC25 USB | ✅ Created |
| [RK3588_PINS.md](RK3588_PINS.md) | Added note referencing RK3576 differences | ✅ Updated |
| [DESIGN_STATUS.md](../DESIGN_STATUS.md) | Updated pigeond status, added RK3576_PINS tracking | ✅ Updated |
| [OVERVIEW.md](../OVERVIEW.md) | Updated pigeond description, platform comparison | ✅ Updated |
| [RK3576_PLATFORM.md](RK3576_PLATFORM.md) | Added GPS row to comparison table, RTK parameters | ✅ Updated |
| [HAL.md](../daemons/core/HAL.md) | Split GPS HAL description by platform | ✅ Updated |
| [RK3576_UBUNTU_STANDARD.md](RK3576_UBUNTU_STANDARD.md) | Added GPS RTK section with architecture diagram | ✅ Updated |

---

## Key Implementation Files

### New/Modified Code

| File | Purpose | Status |
|------|---------|--------|
| `common/hardware/rk3576/gps.py` | ZED-F9P HAL with baud negotiation | 🏗️ To implement |
| `system/ubloxd/pigeond.py` | Updated to support both NEO-M8U and ZED-F9P | 🏗️ To update |
| `system/ubloxd/ec25_ntrip.py` | NTRIP client for RTCM corrections | 🏗️ To implement |
| `system/hardware/rk3576/hardware.py` | Add `get_gps_hal()` method | 🏗️ To update |

---

## Hardware Architecture

### Block Diagram

```
┌──────────────────────────────────────────────────────────────────────┐
│                         RK3576 PREMIUM                                │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐   │
│  │   EC25 4G       │    │   RK3576 SoC    │    │   ZED-F9P-04B   │   │
│  │   Modem         │    │                 │    │   RTK GPS       │   │
│  │                 │    │  ┌───────────┐  │    │                 │   │
│  │  USB CDC-ACM    │◄──►│  │ NTRIP     │  │◄──►│  UART1 (GPIO0)  │   │
│  │  /dev/ttyUSB*   │    │  │ Client    │  │    │  115200 baud    │   │
│  │                 │    │  └───────────┘  │    │                 │   │
│  │  4G LTE ──►     │    │       │         │    │  L1/L2 +        │   │
│  │  Internet       │    │       ▼         │    │  RTCM input     │   │
│  │                 │    │  ┌───────────┐  │    │                 │   │
│  │  NTRIP Caster   │◄───┘  │ pigeond   │  └───►│  ~2cm accuracy  │   │
│  │  (RTK2Go, etc)  │       └───────────┘       │                 │   │
│  └─────────────────┘              │             └─────────────────┘   │
│                                   │                                   │
│                                   ▼                                   │
│                            ┌───────────┐                              │
│                            │ locationd │                              │
│                            │ EKF fusion│                              │
│                            └───────────┘                              │
│                                                                       │
│  Debug Console: UART0 /dev/ttyS0 (GPIO0_B7/C0) - PRESERVED           │
│                                                                       │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Critical Differences from RK3588

### 1. UART Pin Change

| | RK3588 | RK3576 |
|--|--------|--------|
| **GPS UART** | UART7 (`/dev/ttyS7`) | **UART1** (`/dev/ttyS1`) |
| **GPIO Bank** | GPIO4 (128+) | **GPIO0** (0-31) |
| **TX Pin** | GPIO4_B0 | **GPIO0_C1** |
| **RX Pin** | GPIO4_B1 | **GPIO0_C2** |

**Impact:** Device tree and HAL must use different GPIO bank for power/reset control.

### 2. Baud Rate Change

| | NEO-M8U | ZED-F9P |
|--|---------|---------|
| **Factory Default** | 9600 baud | **38400 baud** |
| **Operating Rate** | 115200 baud | 115200 baud |
| **Negotiation** | 9600 → 115200 | **38400 → 115200** |

**Impact:** Different initial baud rate in pigeond initialization code.

### 3. Correction Source

| | NEO-M8U | ZED-F9P |
|--|---------|---------|
| **Corrections** | SBAS (broadcast) | **NTRIP (internet)** |
| **Source** | Satellite | **EC25 4G modem** |
| **Accuracy** | ~1m | **~2cm** |

**Impact:** Requires EC25 modem and NTRIP client implementation.

---

## UART0 Debug Console: PRESERVED

**Critical Decision:** UART0 (`/dev/ttyS0`) is **kept as debug console** - NOT used for GPS.

```
┌─────────────────────────────────────────────────────────────────┐
│  UART0 (ttyS0)        UART1 (ttyS1)        USB (ttyUSB*)        │
│  ─────────────────────────────────────────────────────────────   │
│                                                                  │
│  Debug Console   ←──→  ZED-F9P GPS   ←──→  EC25 4G Modem        │
│  1500000 baud          115200 baud          CDC-ACM              │
│  Boot messages         UBX/NMEA/RTCM        AT + PPP + NTRIP     │
│  Kernel panic          Position data        Internet data        │
│  Recovery access       RTK solution         RTCM corrections     │
│                                                                  │
│  ✅ CRITICAL for field debugging                                 │
│  ✅ No kernel cmdline changes needed                             │
│  ✅ Standard recovery method                                     │
└─────────────────────────────────────────────────────────────────┘
```

---

## Trade-off Analysis

### NEO-M8U (UDR) → ZED-F9P (RTK)

#### ✅ Benefits

| Feature | Improvement | ADAS Impact |
|---------|-------------|-------------|
| **Accuracy** | 1.5m → 2cm (75×) | Lane-level positioning for ALCC |
| **Urban Canyon** | 3-5m → <0.1m | Reliable city driving |
| **Heading** | 3° → 0.3° | Better lane keeping |
| **Update Rate** | 10 Hz → 20 Hz max | Faster response |
| **Dual-Band** | L1 only → L1/L2 | Multipath rejection |

#### ⚠️ Trade-offs

| Feature | Impact | Mitigation |
|---------|--------|------------|
| **No UDR** | Lost in tunnels | Vision-based lane tracking backup |
| **Cellular dependency** | No RTK without 4G | Cache corrections, SBAS fallback |
| **Higher power** | +150mA | Acceptable for ADAS compute |
| **Active antenna** | BOM cost +$15 | Required for L1/L2 |
| **Module cost** | $25 → $150 (+$125) | Premium feature for premium tier |

---

## EOP Parameters Added

```cpp
// common/params_keys.h

// RTK GPS (RK3576 ZED-F9P)
{"EOPRTKEnabled", {PERSISTENT, BOOL, "1"}},           // Enable RTK
{"EOPRTKMode", {PERSISTENT, STRING, "rover"}},        // rover/base
{"EOPNTRIPEnabled", {PERSISTENT, BOOL, "1"}},         // NTRIP client
{"EOPNTRIPCaster", {PERSISTENT, STRING, "rtk2go.com"}},
{"EOPNTRIPPort", {PERSISTENT, INT, "2101"}},
{"EOPNTRIPMount", {PERSISTENT, STRING, ""}},
{"EOPNTRIPUser", {PERSISTENT, STRING, ""}},
{"EOPNTRIPPass", {PERSISTENT, STRING, ""}},
{"EOPRTKTimeout", {PERSISTENT, INT, "10"}},           // RTCM timeout (sec)

// GPS module auto-detection
{"EOPGPSModule", {PERSISTENT, STRING, "auto"}},       // auto/zedf9p/neom8u
{"EOPGPSUpdateRate", {PERSISTENT, INT, "10"}},        // Hz
{"EOPGPSMinAccuracy", {PERSISTENT, FLOAT, "5.0"}},    // Required accuracy (m)
```

---

## Implementation Checklist

### Hardware

- [ ] ZED-F9P-04B module sourcing
- [ ] Active L1/L2 antenna (3.3V Bias-T)
- [ ] UART1 level shifter (if needed)
- [ ] GPIO0 power/reset pins connected
- [ ] EC25 modem with data plan

### Software

- [ ] `common/hardware/rk3576/gps.py` - ZED-F9P HAL
- [ ] `system/ubloxd/ec25_ntrip.py` - NTRIP client
- [ ] `system/ubloxd/pigeond.py` - Platform detection
- [ ] `system/hardware/rk3576/hardware.py` - GPS HAL integration
- [ ] `common/params_keys.h` - RTK parameters

### Testing

- [ ] Baud negotiation (38400 → 115200)
- [ ] UBX message configuration
- [ ] NTRIP connection via EC25
- [ ] RTCM injection to ZED-F9P
- [ ] RTK fixed mode achievement (<2cm)
- [ ] Tunnel fallback (no corrections)
- [ ] Debug console preservation

---

## References

- [PIGEOND.md](../daemons/core/PIGEOND.md) - GPS daemon documentation
- [RK3576_PINS.md](RK3576_PINS.md) - Hardware pinout
- [RK3576_PLATFORM.md](RK3576_PLATFORM.md) - Platform overview
- ZED-F9P Integration Manual: `UBX-18010802`
- ZED-F9P Data Sheet: `UBX-21044850`
