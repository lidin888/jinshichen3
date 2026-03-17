# RTK GPS Documentation Updates Summary

> **Date:** 2026-03-17  
> **Subject:** Documentation updates for ZED-F9P RTK GPS impact on EOP  
> **Scope:** MAPD, NAVD, PIGEOND, HAL, Platform Documentation

---

## Overview

This document summarizes all documentation updates made to reflect the **ZED-F9P-04B RTK GPS** implementation for RK3576 and its impact on map-based features (MAPD, NAVD).

---

## New Documents Created

### 1. RTK_GPS_MIGRATION.md
**Path:** `docs/eop/hardware/RK3576_GPS_RTK_MIGRATION.md`

**Contents:**
- Complete migration guide from NEO-M8U to ZED-F9P
- Hardware architecture diagrams
- UART pin differences (RK3588 vs RK3576)
- Baud rate negotiation strategy
- Trade-off analysis (UDR vs RTK)
- Implementation checklist

**Key Points:**
- UART1 (GPIO0) for ZED-F9P on RK3576
- UART0 preserved for debug console
- EC25 USB for NTRIP corrections
- 38400 → 115200 baud negotiation

---

### 2. RTK_IMPACT_ON_MAPD_NAVD.md
**Path:** `docs/eop/features/RTK_IMPACT_ON_MAPD_NAVD.md`

**Contents:**
- Detailed impact analysis on MAPD and NAVD
- Position accuracy comparison (1.5m vs 0.02m)
- Lane-level map matching benefits
- Enhanced navigation validation
- HD map integration preparation
- Parameter updates required

**Key Findings:**
- MAPD: Lane-level matching vs road-level
- NAVD: 2m validation vs 50m validation
- New capabilities: HD maps, geofencing, lane guidance

---

### 3. RK3576_PINS.md
**Path:** `docs/eop/hardware/RK3576_PINS.md`

**Contents:**
- Complete RK3576 pinout for 5-camera + RTK GPS
- UART mapping (GPIO0 for GPS vs GPIO4 on RK3588)
- ZED-F9P connection diagram
- EC25 USB integration
- GPIO assignments for GPS power/reset

**Critical Difference:**
- RK3576 UART1 on GPIO0_C1/C2 (not GPIO4 like RK3588)

---

## Updated Documents

### 1. PIGEOND.md
**Path:** `docs/eop/daemons/core/PIGEOND.md`

**Changes:**
- Complete rewrite for dual-platform support
- Added ZED-F9P architecture section
- RTK correction flow diagram
- EC25 NTRIP integration
- Baud rate negotiation details
- Updated parameter list (EOPRTK*, EOPNTRIP*)

**Status:** Updated ✅

---

### 2. DESIGN_STATUS.md
**Path:** `docs/eop/DESIGN_STATUS.md`

**Changes:**
- Updated pigeond status to include ZED-F9P
- Added RK3576_PINS to hardware tracking

**Status:** Updated ✅

---

### 3. RK3588_PINS.md
**Path:** `docs/eop/hardware/RK3588_PINS.md`

**Changes:**
- Added note about RK3576 UART differences
- Reference to RK3576_PINS.md for ZED-F9P

**Status:** Updated ✅

---

### 4. OVERVIEW.md
**Path:** `docs/eop/OVERVIEW.md`

**Changes:**
- Updated pigeond description (NEO-M8U / ZED-F9P)
- Platform comparison table updated with GPS info

**Status:** Updated ✅

---

### 5. RK3576_PLATFORM.md
**Path:** `docs/eop/hardware/RK3576_PLATFORM.md`

**Changes:**
- Added GPS row to comparison table
- RTK parameters added (EOPRTKEnabled, EOPNTRIP*)
- ZED-F9P tracking status

**Status:** Updated ✅

---

### 6. HAL.md
**Path:** `docs/eop/daemons/core/HAL.md`

**Changes:**
- Split GPS HAL description by platform
- RK3588: NEO-M8U on UART7
- RK3576: ZED-F9P on UART1 with RTK

**Status:** Updated ✅

---

### 7. RK3576_UBUNTU_STANDARD.md
**Path:** `docs/eop/hardware/RK3576_UBUNTU_STANDARD.md`

**Changes:**
- Added GPS RTK section with architecture diagram
- EC25 USB CDC-ACM driver info
- NTRIP client setup
- ZED-F9P UART configuration

**Status:** Updated ✅

---

### 8. MAPD.md
**Path:** `docs/eop/daemons/core/MAPD.md`

**Changes:**
- Added RTK impact note
- New parameters for RTK precision
- Link to detailed RTK impact analysis

**New Parameters:**
- `EOPMapdRtkPrecision`
- `EOPMapdAccuracyThresholdRtk` (0.1m)
- `EOPMapdAccuracyThresholdStandard` (10m)

**Status:** Updated ✅

---

### 9. NAVD.md
**Path:** `docs/eop/daemons/core/NAVD.md`

**Changes:**
- Added RTK enhancement note
- New parameters for RTK validation
- Lane guidance capability with RTK

**New Parameters:**
- `EOPNavRtkValidation`
- `EOPNavValidationThresholdRtk` (2m)
- `EOPNavValidationThresholdStandard` (50m)
- `EOPNavLaneGuidance`

**Status:** Updated ✅

---

### 10. CORE_FEATURES_INDEX.md
**Path:** `docs/eop/features/CORE_FEATURES_INDEX.md`

**Changes:**
- Added RTK_IMPACT_ON_MAPD_NAVD.md to related documents

**Status:** Updated ✅

---

## Summary of Changes

### Documentation Statistics

| Metric | Count |
|--------|-------|
| **New Documents** | 3 |
| **Updated Documents** | 10 |
| **Total Files Modified** | 13 |

### Key Technical Changes Documented

1. **GPS Module Change**
   - NEO-M8U (RK3588) → ZED-F9P-04B (RK3576)
   - UDR (dead reckoning) → RTK (cm accuracy)
   - UART7 (GPIO4) → UART1 (GPIO0)

2. **RTK Architecture**
   - EC25 4G modem for NTRIP
   - USB CDC-ACM for internet
   - UART1 for ZED-F9P communication
   - RTCM 3.x correction injection

3. **MAPD/NAVD Impact**
   - Lane-level map matching (was road-level)
   - 2m validation threshold (was 50m)
   - HD map readiness

4. **Baud Rate Strategy**
   - Factory default: 38400 (ZED-F9P)
   - Operating: 115200
   - Negotiation required at boot

### Parameter Additions

```cpp
// RTK GPS Parameters
{"EOPRTKEnabled", {PERSISTENT, BOOL, "1"}},
{"EOPNTRIPCaster", {PERSISTENT, STRING, ""}},
{"EOPNTRIPPort", {PERSISTENT, INT, "2101"}},
{"EOPNTRIPMount", {PERSISTENT, STRING, ""}},

// MAPD RTK Parameters
{"EOPMapdRtkPrecision", {PERSISTENT, BOOL, "1"}},
{"EOPMapdAccuracyThresholdRtk", {PERSISTENT, FLOAT, "0.1"}},

// NAVD RTK Parameters
{"EOPNavRtkValidation", {PERSISTENT, BOOL, "1"}},
{"EOPNavValidationThresholdRtk", {PERSISTENT, FLOAT, "2.0"}},
{"EOPNavLaneGuidance", {PERSISTENT, BOOL, "1"}},
```

---

## Implementation Readiness

### Documented Design Decisions

| Decision | Status | Document |
|----------|--------|----------|
| UART0 preserved for debug | ✅ Final | RK3576_PINS.md |
| UART1 for ZED-F9P | ✅ Final | RK3576_PINS.md |
| EC25 USB for NTRIP | ✅ Final | RK3576_GPS_RTK_MIGRATION.md |
| Baud negotiation 38400→115200 | ✅ Final | PIGEOND.md |
| Dual-threshold for RTK/standard | ✅ Final | RTK_IMPACT_ON_MAPD_NAVD.md |

### Implementation Status

| Component | Specification | Code Location | Status |
|-----------|--------------|---------------|--------|
| ZED-F9P HAL | Complete | `common/hardware/rk3576/gps.py` | ✅ **DONE** (commit f98afc76e) |
| Baud negotiation (38400→115200) | UBX-CFG-PRT | `rk3576/gps.py open()` | ⚠️ **In progress** |
| EC25 NTRIP Client | RTCM injection | `system/ubloxd/ntrip.py` | ⬜ TODO |
| MAPD RTK Support | Lane-level matching | `system/mapd/mapd.py` | ⬜ TODO |
| NAVD RTK Support | 2m validation | `system/navd/navd.py` | ⬜ TODO |

---

## References

### Primary Documents
- [PIGEOND.md](./daemons/core/PIGEOND.md) - GPS daemon
- [RK3576_PINS.md](./hardware/RK3576_PINS.md) - Hardware pinout
- [RTK_IMPACT_ON_MAPD_NAVD.md](./features/RTK_IMPACT_ON_MAPD_NAVD.md) - Impact analysis

### Secondary Documents
- [MAPD.md](./daemons/core/MAPD.md) - Map daemon
- [NAVD.md](./daemons/core/NAVD.md) - Navigation daemon
- [RK3576_PLATFORM.md](./hardware/RK3576_PLATFORM.md) - Platform overview

---

## Next Steps

1. **Hardware Procurement**
   - ZED-F9P-04B modules
   - Active L1/L2 antennas
   - EC25 modems with data plans

2. **Software Remaining**
   - ✅ `common/hardware/rk3576/gps.py` — HAL created (commit f98afc76e)
   - ⚠️ Baud negotiation: send `UBX_CFG_PRT_115200` at 38400 on `open()`, reopen at 115200
   - ✅ `system/ubloxd/ntripd.py` — NTRIP client created (NTRIPClient + RTCMWriter + NTRIPd daemon)
   - ⬜ Update `system/ubloxd/pigeond.py` for dual-platform support

3. **Testing**
   - Baud rate negotiation (38400 → 115200)
   - NTRIP connection to caster
   - RTK fixed mode achievement
   - MAPD/NAVD accuracy validation

---

**Document Status:** Complete  
**Last Updated:** 2026-03-17  
**Author:** EOP Design Team
