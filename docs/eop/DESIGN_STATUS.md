# EOP Design Document Status & Next Actions

> **Document Date:** 2026-03-16
> **Purpose:** Comprehensive status of all EOP design documents and implementation

---

## 📊 Overall Status Summary

| Category | Total | ✅ Implemented | ⚠️ Partial | 🏗️ Design Ready | ⏸️ Blocked |
|----------|-------|----------------|------------|------------------|------------|
| **Core Daemons** | 16 | 11 | 0 | 5 | 0 |
| **Enhanced Daemons** | 4 | 3 | 0 | 1 | 0 |
| **Core Controllers** | 10 | 6 | 0 | 2 | 2 |
| **Enhanced Controllers** | 4 | 0 | 0 | 0 | 4 |
| **UI** | 1 | 1 | 0 | 0 | 0 |
| **Hardware** | 7 | 2 | 0 | 5 | 0 |
| **Removals** | 6 | 3 | 0 | 3 | 0 |
| **Total** | 46 | 26 | 0 | 14 | 6 |

**✅ Progress Update:** Core controllers (TJA, VTSC, LCA, DLAT, DLON) and MAPD are now **IMPLEMENTED**.

**Legend:**
- ✅ **Implemented** - Code exists and tested
- 🏗️ **Design Ready** - Design complete, ready to implement
- ⏳ **In Design** - Architecture defined, needs detailed design
- ❌ **Not Started** - Not yet designed

---

## ✅ Implemented (13) - ACTUALLY EXISTS

### Core Daemons (10) - HARDWARE PORTING DONE

| Daemon | Status | File | Notes |
|--------|--------|------|-------|
| **v4l2d** | ✅ Implemented | `system/v4l2d/v4l2d.py` | RK3588 V4L2 capture working |
| **modeld** | ✅ Implemented | `selfdrive/modeld/modeld.py` | RKNN runtime active |
| **socketd** | ✅ Implemented | `system/socketd/socketd.py` | SocketCAN bridge working |
| **pigeond** | ✅ Implemented | `system/ubloxd/pigeond.py` | GPS NEO-M8U working |
| **bluetoothd** | ✅ Implemented | `system/bluetoothd/bluetoothd.py` | BLE GATT active |
| **hardwared** | ✅ Implemented | `system/hardwared/hardwared.py` | Thermal management working |
| **sensord** | ✅ Implemented | `system/sensord/sensord.py` | LSM6DS3 + temp sensors |
| **mapd** | ✅ Implemented | `system/mapd/mapdd.py` | Tile-based OSM pre-loading working |
| **tripd** | 🏗️ Design Ready | `selfdrive/tripd/tripd.py` | Architecture complete, UI exists |
| **Bluetooth Connection GUI** | 🏗️ Design Ready | `selfdrive/ui/qt/network/bluetooth_panel.cc` | WiFi-style pairing UI |

### Hardware (7)

| Component | Status | File | Note |
|-----------|--------|------|------|
| **RK3588_PINS** | ✅ Implemented | `docs/eop/hardware/RK3588_PINS.md` | Interface mapping |
| **DSI_DISPLAY** | 🏗️ Design Ready | `docs/eop/hardware/DSI_DISPLAY.md` | 7-inch MIPI LCD support |
| **UI_SCALING_7INCH** | 🏗️ Design Ready | `docs/eop/hardware/UI_SCALING_7INCH.md` | UI scaling for low PPI |
| **DUAL_DISPLAY** | 🏗️ Design Ready | `docs/eop/hardware/DUAL_DISPLAY.md` | DSI + HDMI debug terminal |
| **RESOURCE_ANALYSIS** | ✅ Implemented | `docs/eop/hardware/RESOURCE_ANALYSIS.md` | NPU/CPU allocation |
| **RK3588 HAL** | ✅ Implemented | `common/hardware/rk3588/` | Hardware abstraction layer |
| **RK3576_PLATFORM** | 🏗️ Design Ready | `docs/eop/hardware/RK3576_PLATFORM.md` | Premium 5-camera + telephoto platform |

### Removals (6)

| Removal | Status | Doc | Note |
|---------|--------|-----|------|
| **PANDAD** | ✅ Done | [PANDAD.md](./removals/PANDAD.md) | SocketCAN replacement |
| **CAMERAD** | ✅ Done | [CAMERAD.md](./removals/CAMERAD.md) | V4L2D replacement |
| **DMONITORING** | ✅ Done | [DMONITORING.md](./removals/DMONITORING.md) | Hardware constraints |
| **Prime** | ✅ Design Ready | [PRIME_REMOVAL.md](./removals/PRIME_REMOVAL.md) | Cloud independence |
| **Firehose** | ✅ Design Ready | [FIREHOSE_REMOVAL.md](./removals/FIREHOSE_REMOVAL.md) | Data upload independence |
| **Comma Server** | ✅ Design Ready | [COMMA_SERVER_REMOVAL.md](./removals/COMMA_SERVER_REMOVAL.md) | Complete cloud removal |
| **loggerd** | ✅ Implemented | `system/loggerd/loggerd.py` | RKMPP encoding working |
| **manager** | ✅ Implemented | `system/manager/manager.py` | Process lifecycle working |
| **locationd** | ✅ Implemented | `selfdrive/locationd/locationd.py` | EKF fusion working |

### Enhanced Daemons (3) - HARDWARE PORTING DONE

| Daemon | Status | File | Notes |
|--------|--------|------|-------|
| **gridd** | ✅ Implemented | `selfdrive/gridd/gridd.py` | SGBM depth + NPU models working |
| **pathd** | ✅ Implemented | `selfdrive/pathd/pathd.py` | Trajectory + collision avoidance |
| **recordd** | ✅ Implemented | `selfdrive/recordd/recordd.py` | DVR recording active |

### Core Controllers (6)

| Controller | Status | File | Notes |
|------------|--------|------|-------|
| **ALCC** | ✅ Implemented | `selfdrive/controls/controlsd.py` | Always Lane Centering working |
| **TJA** | ✅ Implemented | `selfdrive/controls/lib/longcontrol.py` | Progressive accel ramp 0.25→1.2 m/s² |
| **VTSC** | ✅ Implemented | `selfdrive/controls/lib/vtsc.py` | 5-state state machine, curve slowing |
| **LCA** | ✅ Implemented | `selfdrive/controls/lib/desire_helper.py` | Nudgeless mode + delay timer |
| **DLAT** | ✅ Implemented | `selfdrive/controls/lib/dlat.py` | Laneful/Laneless/Auto with hysteresis |
| **DLON** | ✅ Implemented | `selfdrive/controls/lib/dlon.py` | Chill/E2E/Auto, 4 Kalman filters |

---

## 🏗️ Design Ready + Parameters Defined - IMPLEMENT NOW

### Core Daemons/Controllers (4) - READY TO IMPLEMENT

| # | Feature | Document | Target File | Parameters | UI | Est. Effort |
|---|---------|----------|-------------|------------|----|-------------|
| 1 | **MTSC** | [MTSC.md](./controllers/core/MTSC.md) | `mtsc.py` NEW | EOPMTSCEnabled | ✅ | 1 day |
| 2 | **MSLC** | [MSLC.md](./controllers/core/MSLC.md) | `mslc.py` NEW | EOPMSLCEnabled | ⬜ | 1 day |
| 3 | **NAVD** | [NAVD.md](./daemons/core/NAVD.md) | `system/navd/navdd.py` NEW | EOPNavEnabled, EOPNavSource | ✅ | 3 days |
| 4 | **TRIPD** | [TRIPD.md](./daemons/core/TRIPD.md) | `selfdrive/tripd/tripd.py` NEW | EOPTripEnabled | ✅ | 2 days |

---

## ⏳ In Design (10) - NEED DETAILED DESIGN

### Core Daemons (3)

| # | Feature | Document | Status | Blocker |
|---|---------|----------|--------|---------|
| 1 | **NAVD** | [NAVD.md](./daemons/core/NAVD.md) | ⏳ Architecture defined | None |
| 2 | **ATHENA** | [ATHENA.md](./daemons/core/ATHENA.md) | ⏳ Architecture defined | None |
| 3 | **HAL** | [HAL.md](./daemons/core/HAL.md) | ⏳ Architecture defined | None |

### Enhanced Daemons (2)

| # | Feature | Document | Status | Blocker |
|---|---------|----------|--------|---------|
| 4 | **PATHD** | [PATHD.md](./daemons/enhanced/PATHD.md) | ⏳ Needs ELAT/ELON module design | Stereo pipeline |
| 5 | **STEREOD** | [STEREOD.md](./daemons/enhanced/STEREOD.md) | ⏳ Needs calibration tools | Stereo calibration |

### Core Controllers (2)

| # | Feature | Document | Status | Blocker |
|---|---------|----------|--------|---------|
| 6 | **SOC** | [SOC.md](./controllers/core/SOC.md) | ⏳ Needs YOLO fusion design | Stereo integration |
| 7 | **RED** | [RED.md](./controllers/core/RED.md) | ⏳ Architecture defined | Stereo integration |

### Enhanced Controllers (4)

| # | Feature | Document | Status | Blocker |
|---|---------|----------|--------|---------|
| 11 | **ELAT** | [ELAT.md](./controllers/enhanced/ELAT.md) | ⏳ Detailed design complete | Stereo pipeline |
| 12 | **ELON** | [ELON.md](./controllers/enhanced/ELON.md) | ⏳ Detailed design complete | Stereo pipeline |
| 13 | **RCD** | [RCD.md](./controllers/enhanced/RCD.md) | ⏳ Detailed design complete | SceneSeg integration |
| 14 | **AEB** | [AEB.md](./controllers/enhanced/AEB.md) | ⏳ Detailed design complete | Safety validation required |

### UI (1)

| # | Feature | Document | Status |
|---|---------|----------|--------|
| 15 | **EOP Panel** | [UI.md](./ui/UI.md) | ✅ Implemented | `selfdrive/ui/qt/offroad/eop_panel.cc` |

---

## 🎯 REALISTIC Next Actions

### ✅ COMPLETED (Weeks 1-4)

The following have been implemented:
- ✅ **TJA** - Progressive acceleration ramp in `longcontrol.py`
- ✅ **VTSC** - 5-state state machine in `vtsc.py`
- ✅ **LCA** - Nudgeless mode + delay timer in `desire_helper.py`
- ✅ **DLAT** - Laneful/Laneless/Auto in `dlat.py`
- ✅ **DLON** - Chill/E2E/Auto with Kalman filters in `dlon.py`
- ✅ **MAPD** - Tile-based OSM pre-loading in `system/mapd/`

---

### Current Priority: Map-Based Features (MAPD Done, Ready to Implement)

#### Action 1: MTSC Implementation
- **File:** `selfdrive/controls/lib/mtsc.py` (NEW)
- **Work:** Map Turn Speed Control using MAPD curvature data
- **Time:** 1 day
- **Dependencies:** MAPD ✅ Done
- **Test:** Highway curves, urban turns

#### Action 2: MSLC Implementation
- **File:** `selfdrive/controls/lib/mslc.py` (NEW)
- **Work:** Map Speed Limit Control using MAPD speed limit data
- **Time:** 1 day
- **Dependencies:** MAPD ✅ Done
- **Test:** Speed limit zones

---

### Next Priority: Navigation & Trip

#### Action 3: NAVD Implementation
- **File:** `system/navd/navdd.py` (NEW)
- **Work:** BLE GATT service for navigation bridge
- **Time:** 3 days
- **Dependencies:** None

#### Action 4: TRIPD Implementation
- **File:** `selfdrive/tripd/tripd.py` (NEW)
- **Work:** Trip statistics daemon
- **Time:** 2 days
- **Dependencies:** None

---

### Future: Enhanced Features (After Stereo Pipeline)

#### Action 5: Stereo Pipeline Setup
- **Work:** SGBM calibration, depth validation
- **Time:** 1 week
- **Blocks:** ELAT, ELON, RCD, AEB

#### Action 6: Enhanced Controllers
- **Work:** ELAT, ELON, RCD implementation
- **Time:** 1 week each (parallel possible)

---

## 📋 Document Completeness Status

### Complete Documents - Implementation Status

| Document | Status | Implementation |
|----------|--------|----------------|
| [TJA.md](./controllers/core/TJA.md) | ✅ Complete | ✅ Implemented (`longcontrol.py`) |
| [VTSC.md](./controllers/core/VTSC.md) | ✅ Complete | ✅ Implemented (`vtsc.py`) |
| [LCA.md](./controllers/core/LCA.md) | ✅ Complete | ✅ Implemented (`desire_helper.py`) |
| [DLAT.md](./controllers/core/DLAT.md) | ✅ Complete | ✅ Implemented (`dlat.py`) |
| [DLON.md](./controllers/core/DLON.md) | ✅ Complete | ✅ Implemented (`dlon.py`) |
| [MAPD.md](./daemons/core/MAPD.md) | ✅ Complete | ✅ Implemented (`system/mapd/`) |
| [MTSC.md](./controllers/core/MTSC.md) | ✅ Complete | 🏗️ Ready (MAPD done) |
| [MSLC.md](./controllers/core/MSLC.md) | ✅ Complete | 🏗️ Ready (MAPD done) |
| [ELAT.md](./controllers/enhanced/ELAT.md) | ✅ Complete | ⏳ Blocked on stereo |
| [ELON.md](./controllers/enhanced/ELON.md) | ✅ Complete | ⏳ Blocked on stereo |
| [RCD.md](./controllers/enhanced/RCD.md) | ✅ Complete | ⏳ Blocked on SceneSeg |
| [AEB.md](./controllers/enhanced/AEB.md) | ✅ Complete | ⏳ Safety validation required |
| [NAVD.md](./daemons/core/NAVD.md) | ✅ Complete | 🏗️ Ready to implement |
| [TRIPD.md](./daemons/core/TRIPD.md) | ✅ Complete | 🏗️ Ready to implement |
| [UI.md](./ui/UI.md) | ✅ Complete | ✅ Implemented (`eop_panel.cc`) |
| [PRIME_REMOVAL.md](./removals/PRIME_REMOVAL.md) | ✅ Complete | ⏳ Architecture ready |
| [FIREHOSE_REMOVAL.md](./removals/FIREHOSE_REMOVAL.md) | ✅ Complete | ⏳ Architecture ready |
| [COMMA_SERVER_REMOVAL.md](./removals/COMMA_SERVER_REMOVAL.md) | ✅ Complete | 🏗️ Comprehensive removal design |
| [DSI_DISPLAY.md](./hardware/DSI_DISPLAY.md) | ✅ Complete | ⏳ Architecture ready |
| [RK3576_PLATFORM.md](./hardware/RK3576_PLATFORM.md) | ✅ Complete | 📋 Future platform design |
| [UI_SCALING_7INCH.md](./hardware/UI_SCALING_7INCH.md) | ✅ Complete | ⏳ Architecture ready |
| [DUAL_DISPLAY.md](./hardware/DUAL_DISPLAY.md) | ✅ Complete | ⏳ Architecture ready |
| [BLUETOOTH_CONNECTION.md](./daemons/core/BLUETOOTH_CONNECTION.md) | ✅ Complete | ⏳ Architecture ready |

---

## ✅ Implementation Status (Code Audit Results)

### What's ACTUALLY Implemented

| Component | Parameters | UI Toggle | Controller Code | Status |
|-----------|------------|-----------|-----------------|--------|
| **v4l2d** | N/A | N/A | ✅ `system/v4l2d/v4l2d.py` | **VERIFIED** |
| **gridd** | N/A | N/A | ✅ `selfdrive/gridd/gridd.py` | **VERIFIED** |
| **pathd** | N/A | N/A | ✅ `selfdrive/pathd/pathd.py` | **VERIFIED** |
| **socketd** | N/A | N/A | ✅ `system/socketd/socketd.py` | **VERIFIED** |
| **ALCC** | EOPLatALCC | ✅ | ✅ `controlsd.py:94-112` | **VERIFIED** |
| **TJA** | EOPTJAEnabled, EOPTJAMaxHoldMinutes | ✅ | ✅ `longcontrol.py` | **VERIFIED** |
| **VTSC** | EOPVTSCEnabled, EOPTSCTargetLatAccel | ✅ | ✅ `vtsc.py` | **VERIFIED** |
| **LCA** | EOPLCAEnabled, EOPAutoLaneChange, etc. | ✅ | ✅ `desire_helper.py` | **VERIFIED** |
| **DLAT** | EOPDLatMode, EOPDLPCurvesEnabled | ✅ | ✅ `dlat.py` | **VERIFIED** |
| **DLON** | EOPDLonEnabled, EOPDLonMode | ✅ | ✅ `dlon.py` | **VERIFIED** |
| **MAPD** | EOPMapdEnabled | ✅ | ✅ `system/mapd/` | **VERIFIED** |
| **EOP Panel** | All above | ✅ | ✅ `eop_panel.cc` | **VERIFIED** |

### Pending Implementation

| Component | Parameters | UI Toggle | Controller Code | Status |
|-----------|------------|-----------|-----------------|--------|
| **MTSC** | EOPMTSCEnabled | ✅ | ❌ NONE | 🏗️ Ready (MAPD done) |
| **MSLC** | EOPMSLCEnabled | ⬜ | ❌ NONE | 🏗️ Ready (MAPD done) |
| **NAVD** | EOPNavEnabled, EOPNavSource | ✅ | ❌ NONE | 🏗️ Ready to implement |
| **TRIPD** | EOPTrip* | ✅ | ❌ NONE | 🏗️ Ready to implement |
| **ELAT/ELON/RCD/AEB** | Various | ✅ | ❌ NONE | ⏳ Stereo features pending |
| **Bluetooth Conn GUI** | N/A | ✅ | ⚠️ Partial | UI partial, needs integration |
| **Dual Display** | EOPDisplay* | ✅ | ⚠️ Partial | Design ready, needs DisplayD |

### Current Critical Path

```
NOW:     MTSC + MSLC (MAPD done, ready to implement)
         ↓
Week 1:  NAVD + TRIPD (parallel)
         ↓
Week 2+: Stereo setup → ELAT/ELON/RCD
```

---

## 🎯 Recommended Immediate Actions

### ✅ Completed
- ✅ TJA - Progressive acceleration ramp implemented
- ✅ VTSC - 5-state state machine implemented
- ✅ LCA - Nudgeless mode + delay timer implemented
- ✅ DLAT - Laneful/Laneless/Auto implemented
- ✅ DLON - Chill/E2E/Auto with Kalman filters implemented
- ✅ MAPD - Tile-based OSM daemon implemented

### This Week
1. **MTSC Implementation** - 1 day, create `mtsc.py`
   - Map Turn Speed Control using MAPD curvature data
   - Integrate into `longitudinal_planner.py`

2. **MSLC Implementation** - 1 day, create `mslc.py`
   - Map Speed Limit Control using MAPD speed limit data
   - Integrate into `longitudinal_planner.py`

### Next Week
3. **NAVD Daemon** - 3 days, create `system/navd/`
4. **TRIPD Daemon** - 2 days, create `selfdrive/tripd/`

---

## 📝 Document Maintenance

**Last Updated:** 2026-03-16
**Next Review:** After MTSC/MSLC implementation
**Update Trigger:** Implementation milestones

**Document Status:** Core controllers (TJA, VTSC, LCA, DLAT, DLON) and MAPD are now implemented. Next: MTSC, MSLC, NAVD, TRIPD.
