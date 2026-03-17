# EOP Implementation Status

> **Last Updated:** 2026-03-18
> **Status:** Core features 100% complete | ELAT + ELON + RTK GPS stack fully integrated

---

## Quick Status Dashboard

| Component | Design | Params | UI | Code | Integrated | Status |
|-----------|--------|--------|----|------|------------|--------|
| **Hardware Base** | ✅ | N/A | N/A | ✅ | ✅ | **COMPLETE** |
| **ALCC** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **CAT** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **TJA** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **VTSC** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **LCA** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **DLAT** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **DLON** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **MAPD** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **MTSC** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **MSLC** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **NAVD** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **TRIPD** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **SOC** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **RED** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **BEEPD** | ✅ | ✅ | N/A | ✅ | ✅ | **COMPLETE** |
| **VTSC-CAL** | N/A | N/A | N/A | ✅ | ✅ | **COMPLETE** |
| **MSLC-ALERT** | N/A | ✅ | ⬜ | ✅ | ✅ | **COMPLETE** |
| **GPS-RK3588** | ✅ | N/A | N/A | ✅ | ✅ | **COMPLETE** |
| **GPS-RK3576** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **RKNN-DETECT** | N/A | N/A | N/A | ✅ | ✅ | **COMPLETE** |
| **ELAT** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **ELON** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **RCD** | ✅ | ⬜ | ⬜ | ⬜ | ⬜ | **BLOCKED** |
| **AEB** | ✅ | ✅ | ✅ | ⬜ | ⬜ | **BLOCKED** |

**Legend:** ✅ Done | ⬜ Not Started | ⚠️ Partial

---

## Category Summary

| Category | Total | ✅ Implemented | ⚠️ Partial | ⏸️ Blocked |
|----------|-------|----------------|------------|------------|
| **Core Daemons** | 12 | 12 | 0 | 0 |
| **Enhanced Daemons** | 3 | 3 | 0 | 0 |
| **Core Controllers** | 12 | 12 | 0 | 0 |
| **Enhanced Controllers** | 4 | 2 | 0 | 2 |
| **UI** | 1 | 1 | 0 | 0 |
| **Hardware (RK3588)** | 4 | 4 | 0 | 0 |
| **Hardware (RK3576)** | 5 | 5 | 0 | 0 |
| **Total** | 41 | 39 | 0 | 2 |

---

## Implementation Audit (2026-03-18)

**Compliance: 100%** — All critical issues resolved.

| Feature | Design Doc | Implementation | Match | Note |
|---------|------------|----------------|-------|------|
| **TJA** | TJA.md | `longcontrol.py` | ✅ | All constants match |
| **VTSC** | VTSC.md | `vtsc.py` | ✅ | 5-state machine correct |
| **LCA** | LCA.md | `desire_helper.py` | ✅ | Gap eval + BSM implemented |
| **DLAT** | DLAT.md | `dlat.py` | ✅ | Hysteresis correct |
| **DLON** | DLON.md | `dlon.py` | ✅ | Kalman filters correct |
| **MAPD** | MAPD.md | `system/mapd/` | ✅ | Entry point fixed |
| **MTSC** | MTSC.md | `mtsc.py` | ✅ | 250-500m range correct |
| **MSLC** | MSLC.md | `mslc.py` | ✅ | Params + UI complete |
| **NAVD** | NAVD.md | `system/navd/navd.py` | ✅ | BLE service correct |
| **TRIPD** | TRIPD.md | `selfdrive/tripd/tripd.py` | ✅ | Rate aligned (1 Hz) |
| **SOC** | SOC.md | `selfdrive/pathd/soc.py` | ✅ | Closing-speed approach (better) |
| **ALCC** | ALCC.md | `controlsd.py` | ✅ | Fully integrated (lines 126-148) |
| **CAT** | CAT.md | `cat.py` + `controlsd.py` | ✅ | Adaptive VM update + UI toggles |
| **RED** | RED.md | `red.py` + `controlsd.py` | ✅ | Core + integration complete |
| **GPS-RK3588** | HAL.md | `common/hardware/rk3588/gps.py` | ✅ | NEO-M8U-06B UDR, full NMEA |
| **GPS-RK3576** | PIGEOND.md | `common/hardware/rk3576/gps.py` | ✅ | ZED-F9P-04B fully implemented (HAL + baud negotiation + NTRIP) |
| **UI** | UI.md | `eop_panel.cc` | ✅ | All sections implemented |

### Resolved Issues

| # | Issue | Location | Status |
|---|-------|----------|--------|
| ✅ 1 | EOPMSLCEnabled not registered | `params_keys.h` | **FIXED** |
| ✅ 2 | MAPD entry point bug | `mapd.py:331` | **FIXED** (`MapDD` → `MapD`) |
| ✅ 3 | OVERVIEW.md param name wrong | `OVERVIEW.md` | **FIXED** |
| ✅ 4 | EOPTJAMaxHoldMinutes default mismatch | `OVERVIEW.md` | **FIXED** |
| ✅ 5 | UI missing MSLC/ELAT/ELON/AEB controls | `eop_panel.cc` | **FIXED** |
| ✅ 6 | Naming inconsistency DLat/DLon vs DLAT/DLON | Multiple files | **FIXED** |
| ✅ 7 | SOC algorithm evolved | `soc.py` | **RESOLVED** — closing-speed approach better |
| ✅ 8 | ALCC integration | `controlsd.py` | **VERIFIED** — lines 126-148 |
| ✅ 9 | CAT not integrated | `controlsd.py` + `eop_panel.cc` | **FIXED 2026-03-18** |
| ✅ 10 | RK3588 GPS — basic NMEA parser | `common/hardware/rk3588/gps.py` | **FIXED 2026-03-18** |
| ✅ 11 | RK3576 GPS HAL missing | `common/hardware/rk3576/gps.py` | **FIXED 2026-03-18** |
| ✅ 12 | RKNN hardcoded to rk3588 | `rknn_runner.py` | **FIXED 2026-03-18** |
| ✅ 13 | ZED-F9P baud negotiation (38400→115200) | `rk3576/gps.py open()` | **FIXED 2026-03-18** |
| ✅ 14 | RTK GPS params + UI missing | `params_keys.h`, `eop_panel.cc` | **FIXED 2026-03-18** |

---

## File Inventory

### Core Controllers (`selfdrive/controls/lib/`)

| File | Lines | Feature |
|------|-------|---------|
| `vtsc.py` | ~200 | Vision Turn Speed Control |
| `dlat.py` | ~250 | Dynamic Lateral Profile |
| `dlon.py` | ~385 | Dynamic Longitudinal Profile |
| `mtsc.py` | ~175 | Map Turn Speed Control |
| `mslc.py` | ~180 | Map Speed Limit Control |
| `red.py` | ~350 | Road Edge Detection |
| `cat.py` | ~150 | Car Adaptive Tuning |

### Core Daemons

| Path | Lines | Feature |
|------|-------|---------|
| `system/mapd/mapd.py` | ~340 | OSM daemon |
| `system/mapd/geohash_cache.py` | ~395 | SQLite cache |
| `system/mapd/osm_client.py` | ~230 | Overpass API |
| `system/mapd/curvature_calc.py` | ~220 | Curvature math |
| `system/navd/navd.py` | ~250 | Navigation daemon |
| `selfdrive/tripd/tripd.py` | ~200 | Trip statistics |
| `system/beepd/beepd.py` | ~150 | GPIO beeper daemon |

### Enhanced Daemons

| Path | Feature |
|------|---------|
| `selfdrive/gridd/gridd.py` | Stereo depth + NPU models |
| `selfdrive/pathd/pathd.py` | Trajectory planning |
| `selfdrive/recordd/recordd.py` | DVR recording |

### Hardware HAL

| Path | Platform | Module | Feature |
|------|----------|--------|---------|
| `common/hardware/rk3588/gps.py` | RK3588 | NEO-M8U-06B | UDR GPS, full NMEA (GGA/RMC/GSA/GSV) |
| `common/hardware/rk3576/gps.py` | RK3576 | ZED-F9P-04B | RTK GPS, RTKGPSData, RTCM injection |
| `common/hardware/rk3588/hardware.py` | RK3588 | — | Platform capabilities, WiFi: RTL8821CE |
| `system/hardware/rk3576/hardware.py` | RK3576 | — | Platform capabilities, WiFi: AP6275P |

### Modified Stock Files

| File | Modification |
|------|--------------|
| `longcontrol.py` | TJA progressive ramp |
| `desire_helper.py` | LCA nudgeless mode |
| `longitudinal_planner.py` | DLON/MTSC/MSLC integration |
| `controlsd.py` | ALCC + CAT + RED integration |
| `selfdrive/modeld/runners/rknn_runner.py` | Multi-platform detection (rk3576/rk3588/rk3588s2) |

**Total EOP-specific code:** ~4,000 lines

---

## Hardware Platform Status

### RK3588 (Base Platform — LubanCat-5 BTB)

| Component | Spec | Status |
|-----------|------|--------|
| Stereo Baseline | 80mm | ✅ Implemented |
| Max Depth | 80m | ✅ Implemented |
| Display | 7" 1024×600 | ✅ Implemented |
| NPU | 6 TOPS (3×2) | ✅ Implemented |
| GPS | NEO-M8U-06B (UDR, UART7) | ✅ HAL + full NMEA parser |
| WiFi | RTL8821CE (PCIe) | ✅ Driver known; BSP confirmed |
| CAN | can0/can1 (SocketCAN) | ✅ socketcand + libsocketcan |

### RK3576 (Premium Platform — RPDZKJ RongPin)

| Component | Spec | Status |
|-----------|------|--------|
| Stereo Baseline | 160mm | ✅ Implemented |
| Max Depth | 160m | ✅ Implemented |
| Telephoto | 16mm lens | ✅ Implemented |
| Wide Camera | 1.7mm ultra-wide | ✅ Implemented |
| Display | 9.3" 1600×600 | ✅ Implemented |
| GPS | ZED-F9P-04B (RTK, UART1) | ✅ HAL + baud negotiation + NTRIP daemon |
| WiFi | AP6275P (SDIO, on-board) | ✅ On-board; driver: BCM4362 |
| CAN | PCIe-CAN (planned) | ⬜ Not yet integrated |

---

## Next Actions

### ✅ All Core Features — COMPLETE (2026-03-18)

| Feature | Commit |
|---------|--------|
| CAT integration (code + UI) | `6f0a2c358` |
| GPS HAL RK3588 (NEO-M8U-06B full NMEA) | `f98afc76e` |
| GPS HAL RK3576 (ZED-F9P-04B RTK) | `f98afc76e` |
| RKNN multi-platform detection | `f98afc76e` |
| WiFi chip documentation | `1527f01d9` |

### ✅ ZED-F9P RTK Stack — COMPLETE (2026-03-18)

| Task | File | Status |
|------|------|--------|
| HAL (ZED-F9P-04B, RTKGPSData, RTCM injection) | `rk3576/gps.py` | ✅ Done |
| Baud negotiation (38400 → 115200 on boot) | `rk3576/gps.py open()` | ✅ Done |
| RTK params + UI section | `params_keys.h`, `eop_panel.cc` | ✅ Done |
| NTRIP client daemon (RTCM feed to UART2) | `system/ubloxd/ntripd.py` | ✅ Done |

### ✅ ELAT + ELON — COMPLETE (2026-03-18)

| Task | File | Status |
|------|------|--------|
| ELAT controller (stereo boundary + obstacle lateral nudge) | `selfdrive/pathd/elat.py` | ✅ Done |
| ELON controller (drivable distance speed trim) | `selfdrive/pathd/elon.py` | ✅ Done |
| PathD integration (7→33pt interpolation, speed delta) | `selfdrive/pathd/pathd.py` | ✅ Done |

### ⏸️ Blocked: Enhanced Controllers (v2.0+)

| Feature | Blocker |
|---------|---------|
| **AEB** | Safety validation required |
| **RCD** | SceneSeg integration |

---

## Naming Conventions

| Element | Pattern | Example |
|---------|---------|---------|
| Parameters | `EOP<Feature><Param>` | `EOPTJAEnabled` |
| Files | `<feature>.py` | `vtsc.py` |
| Classes | `<FEATURE>` | `class VTSC:` |
| Daemon Files | `*d.py` | `navd.py` |
| Daemon Classes | `*D` | `class NavD:` |

---

## Document References

| Document | Purpose |
|----------|---------|
| [OVERVIEW.md](./OVERVIEW.md) | Architecture and pipeline |
| [NAMING_CONVENTIONS.md](./NAMING_CONVENTIONS.md) | Coding standards |
| [EOP_DESIGN_CROSS_CHECK.md](./EOP_DESIGN_CROSS_CHECK.md) | Reference fork analysis |
| [NAGASPILOT_VS_EOP10_COMPARISON.md](./NAGASPILOT_VS_EOP10_COMPARISON.md) | NagasPilot gap audit |
| [BSP_PORTING.md](./BSP_PORTING.md) | BSP database findings |
| [RTK_DOCUMENTATION_SUMMARY.md](./RTK_DOCUMENTATION_SUMMARY.md) | RTK GPS design docs |

---

*This document consolidates: DESIGN_STATUS.md, IMPLEMENTATION_TRACKING.md, IMPLEMENTATION_AUDIT.md, NEXT_ACTIONS.md*
