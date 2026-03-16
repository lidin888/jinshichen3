# EOP Design Document Status & Next Actions

> **Document Date:** 2026-03-15  
> **Purpose:** Comprehensive status of all EOP design documents and implementation

---

## 📊 Overall Status Summary

| Category | Total | ✅ Implemented | ⚠️ Partial | 🏗️ Design Ready | ⏸️ Blocked |
|----------|-------|----------------|------------|------------------|------------|
| **Core Daemons** | 16 | 10 | 0 | 6 | 0 |
| **Enhanced Daemons** | 4 | 2 | 0 | 2 | 0 |
| **Core Controllers** | 10 | 1 | 1 | 6 | 2 |
| **Enhanced Controllers** | 4 | 0 | 0 | 0 | 4 |
| **UI** | 1 | 1 | 0 | 0 | 0 |
| **Hardware** | 7 | 2 | 0 | 5 | 0 |
| **Removals** | 6 | 3 | 0 | 3 | 0 |
| **Total** | 46 | 19 | 1 | 20 | 6 |

**⚠️ Reality Check:** Parameters + UI exist for all features, but controller code is MISSING for most.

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

### Enhanced Daemons (2) - HARDWARE PORTING DONE

| Daemon | Status | File | Notes |
|--------|--------|------|-------|
| **gridd** | ✅ Implemented | `selfdrive/gridd/gridd.py` | SGBM depth + NPU models working |
| **recordd** | ✅ Implemented | `selfdrive/recordd/recordd.py` | DVR recording active |

### Core Controllers (1)

| Controller | Status | File | Notes |
|------------|--------|------|-------|
| **ALCC** | ✅ Implemented | `selfdrive/controls/controlsd.py` | Always Lane Centering working |

---

## ⚠️ Partially Implemented (1)

### Core Controllers (1)

| Feature | Document | Implementation | Status | Gap |
|---------|----------|----------------|--------|-----|
| **LCA** | [LCA.md](./controllers/core/LCA.md) | `selfdrive/pathd/lane_change.py` | ⚠️ Partial | Stock lane change works; EOP enhancements (nudgeless, TTC gap, delay) missing |

---

## 🏗️ Design Ready + Parameters Defined - IMPLEMENT NOW

### Core Controllers (6) - CODE MISSING DESPITE UI EXISTING

| # | Feature | Document | Target File | Parameters | UI | Est. Effort |
|---|---------|----------|-------------|------------|----|-------------|
| 1 | **TJA** | [TJA.md](./controllers/core/TJA.md) | `longcontrol.py` | EOPTJAEnabled, EOPTJAMaxHoldMinutes | ✅ | 2 hours |
| 2 | **VTSC** | [VTSC.md](./controllers/core/VTSC.md) | `vtsc.py` NEW | EOPVTSCEnabled, EOPTSCTargetLatAccel | ✅ | 1 day |
| 3 | **DLAT** | [DLAT.md](./controllers/core/DLAT.md) | `dlat.py` NEW | EOPDLatMode, EOPDLPCurvesEnabled | ✅ | 2 days |
| 4 | **DLON** | [DLON.md](./controllers/core/DLON.md) | `dlon.py` NEW | EOPDLonEnabled, EOPDLonMode | ✅ | 3 days |
| 5 | **NAVD** | [NAVD.md](./daemons/core/NAVD.md) | `system/navd/navdd.py` NEW | EOPNavEnabled, EOPNavSource | ✅ | 3 days |
| 6 | **MAPD** | [MAPD.md](./daemons/core/MAPD.md) | `system/mapd/mapdd.py` NEW | EOPMapdEnabled | ✅ | 5 days |

---

## ⏳ In Design (14) - NEED DETAILED DESIGN

### Core Daemons (4)

| # | Feature | Document | Status | Blocker |
|---|---------|----------|--------|---------|
| 1 | **NAVD** | [NAVD.md](./daemons/core/NAVD.md) | ⏳ Architecture defined | None |
| 2 | **MAPD** | [MAPD.md](./daemons/core/MAPD.md) | ⏳ Architecture defined | None |
| 3 | **ATHENA** | [ATHENA.md](./daemons/core/ATHENA.md) | ⏳ Architecture defined | None |
| 4 | **HAL** | [HAL.md](./daemons/core/HAL.md) | ⏳ Architecture defined | None |

### Enhanced Daemons (2)

| # | Feature | Document | Status | Blocker |
|---|---------|----------|--------|---------|
| 5 | **PATHD** | [PATHD.md](./daemons/enhanced/PATHD.md) | ⏳ Needs ELAT/ELON module design | Stereo pipeline |
| 6 | **STEREOD** | [STEREOD.md](./daemons/enhanced/STEREOD.md) | ⏳ Needs calibration tools | Stereo calibration |

### Core Controllers (3)

| # | Feature | Document | Status | Blocker |
|---|---------|----------|--------|---------|
| 7 | **MTSC** | [MTSC.md](./controllers/core/MTSC.md) | ⏳ Needs MAPD integration | MAPD not implemented |
| 8 | **MSLC** | [MSLC.md](./controllers/core/MSLC.md) | ⏳ Needs MAPD integration | MAPD not implemented |
| 9 | **SOC** | [SOC.md](./controllers/core/SOC.md) | ⏳ Needs YOLO fusion design | Stereo integration |
| 9 | **RED** | [RED.md](./controllers/core/RED.md) | ⏳ Architecture defined | Stereo integration |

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

### Week 1: Quick Wins (START HERE)

Based on actual implementation status:

#### Action 1: TJA Implementation
- **File:** `selfdrive/controls/lib/longcontrol.py`
- **Work:** Add ~15 lines for progressive acceleration ramp
- **Time:** 1 day
- **Dependencies:** None (modifies existing file)
- **Test:** Traffic jam scenario

#### Action 2: VTSC Implementation
- **File:** `selfdrive/controls/lib/vtsc.py` (NEW)
- **Work:** Create controller class with 5-state state machine
- **Time:** 2 days
- **Dependencies:** modelV2 output
- **Test:** Highway curves, urban turns

#### Action 3: Begin NAVD Design → Implementation
- **File:** `system/navd/navdd.py` (NEW)
- **Work:** BLE GATT service for navigation bridge
- **Time:** 3 days start
- **Dependencies:** None

---

### Week 2-3: Core Controllers

#### Action 4: LCA Implementation
- **File:** `selfdrive/controls/lib/lane_change.py` modifications (NEW)
- **Work:** Gap evaluation, lane width validation, nudgeless mode
- **Time:** 3-4 days
- **Test:** Highway lane changes

#### Action 5: DLAT Implementation
- **File:** `selfdrive/controls/lib/dlat.py` (NEW)
- **Work:** Laneful/Laneless switching logic
- **Time:** 5 days
- **Test:** Various road conditions

#### Action 6: DLON Implementation
- **File:** `selfdrive/controls/lib/dlon.py` (NEW)
- **Work:** DEC state machine with Kalman filters
- **Time:** 7 days (parallel with DLAT)
- **Test:** Urban driving, traffic lights

---

### Week 4-5: Infrastructure

#### Action 7: MAPD Implementation
- **File:** `system/mapd/mapdd.py` (NEW)
- **Work:** OSM Overpass API client, SQLite caching
- **Time:** 7 days
- **Critical Path:** YES (blocks MTSC/MSLC)

#### Action 8: NAVD Completion
- **File:** `system/navd/navdd.py`
- **Work:** Complete BLE integration, route processing
- **Time:** 3 days (finish from Week 1)

---

### Week 6+: Advanced Features (After Infrastructure)

#### Action 9: MTSC/MSLC Implementation
- **Blocked by:** MAPD completion
- **Time:** 2-3 days each

#### Action 10: Stereo Pipeline Setup
- **Work:** SGBM calibration, depth validation
- **Time:** 1 week
- **Blocks:** ELAT, ELON, RCD, AEB

#### Action 11: Enhanced Controllers
- **Work:** ELAT, ELON, RCD implementation
- **Time:** 1 week each (parallel possible)

---

## 📋 Document Completeness Status

### Complete Documents (Ready for Implementation)

| Document | Status | Implementation |
|----------|--------|----------------|
| [TJA.md](./controllers/core/TJA.md) | ✅ Complete | ⏳ Not started |
| [VTSC.md](./controllers/core/VTSC.md) | ✅ Complete | ⏳ Not started |
| [LCA.md](./controllers/core/LCA.md) | ✅ Complete | ⏳ Not started |
| [DLAT.md](./controllers/core/DLAT.md) | ✅ Complete | ⏳ Not started |
| [DLON.md](./controllers/core/DLON.md) | ✅ Complete | ⏳ Not started |
| [MTSC.md](./controllers/core/MTSC.md) | ✅ Complete | ⏳ Blocked on MAPD |
| [MSLC.md](./controllers/core/MSLC.md) | ✅ Complete | ⏳ Blocked on MAPD |
| [ELAT.md](./controllers/enhanced/ELAT.md) | ✅ Complete | ⏳ Blocked on stereo |
| [ELON.md](./controllers/enhanced/ELON.md) | ✅ Complete | ⏳ Blocked on stereo |
| [RCD.md](./controllers/enhanced/RCD.md) | ✅ Complete | ⏳ Blocked on SceneSeg |
| [AEB.md](./controllers/enhanced/AEB.md) | ✅ Complete | ⏳ Safety validation required |
| [NAVD.md](./daemons/core/NAVD.md) | ✅ Complete | ⏳ Architecture only |
| [MAPD.md](./daemons/core/MAPD.md) | ✅ Complete | ⏳ Architecture only |
| [UI.md](./ui/UI.md) | ✅ Complete | ⏳ Architecture only |
| [TRIPD.md](./daemons/core/TRIPD.md) | ✅ Complete | 🏗️ Design ready, UI exists |
| [PRIME_REMOVAL.md](./removals/PRIME_REMOVAL.md) | ✅ Complete | ⏳ Architecture ready |
| [FIREHOSE_REMOVAL.md](./removals/FIREHOSE_REMOVAL.md) | ✅ Complete | ⏳ Architecture ready |
| [COMMA_SERVER_REMOVAL.md](./removals/COMMA_SERVER_REMOVAL.md) | ✅ Complete | 🏗️ Comprehensive removal design |
| [DSI_DISPLAY.md](./hardware/DSI_DISPLAY.md) | ✅ Complete | ⏳ Architecture ready |
| [RK3576_PLATFORM.md](./hardware/RK3576_PLATFORM.md) | ✅ Complete | 📋 Future platform design |
| [UI_SCALING_7INCH.md](./hardware/UI_SCALING_7INCH.md) | ✅ Complete | ⏳ Architecture ready |
| [DUAL_DISPLAY.md](./hardware/DUAL_DISPLAY.md) | ✅ Complete | ⏳ Architecture ready |
| [BLUETOOTH_CONNECTION.md](./daemons/core/BLUETOOTH_CONNECTION.md) | ✅ Complete | ⏳ Architecture ready |

---

## ⚠️ Reality Check

### What's ACTUALLY Implemented (Code Audit Results)

| Component | Parameters | UI Toggle | Controller Code | Status |
|-----------|------------|-----------|-----------------|--------|
| **v4l2d** | N/A | N/A | ✅ `system/v4l2d/v4l2d.py` | **VERIFIED** |
| **gridd** | N/A | N/A | ✅ `selfdrive/gridd/gridd.py` | **VERIFIED** |
| **pathd** | N/A | N/A | ✅ `selfdrive/pathd/pathd.py` | **VERIFIED** |
| **socketd** | N/A | N/A | ✅ `system/socketd/socketd.py` | **VERIFIED** |
| **ALCC** | EOPLatALCC | ✅ | ✅ `controlsd.py:94-112` | **VERIFIED** |
| **LCA** | EOPLCAEnabled, EOPAutoLaneChange, etc. | ✅ | ⚠️ Partial | Stock only, EOP enhancements missing |
| **TJA** | EOPTJAEnabled, EOPTJAMaxHoldMinutes | ✅ | ❌ NONE | `longcontrol.py` uses stock `startAccel` |
| **VTSC** | EOPVTSCEnabled, EOPTSCTargetLatAccel | ✅ | ❌ NONE | File doesn't exist |
| **MTSC** | EOPMTSCEnabled | ✅ | ❌ NONE | Blocked on MAPD |
| **MSLC** | None yet | ❌ | ❌ NONE | Blocked on MAPD |
| **DLAT** | EOPDLatMode, EOPDLPCurvesEnabled | ✅ | ❌ NONE | File doesn't exist |
| **DLON** | EOPDLonEnabled, EOPDLonMode | ✅ | ❌ NONE | File doesn't exist |
| **NAVD** | EOPNavEnabled, EOPNavSource | ✅ | ❌ NONE | Directory doesn't exist |
| **MAPD** | EOPMapdEnabled | ✅ | ❌ NONE | Directory doesn't exist |
| **ELAT/ELON/RCD/AEB** | Various | ✅ | ❌ NONE | Stereo features pending |
| **EOP Panel** | All above | ✅ | ✅ `eop_panel.cc` | **VERIFIED** |
| **TripD** | EOPTrip* | ✅ | ⚠️ Partial | UI done, daemon architecture ready |
| **Bluetooth Conn GUI** | N/A | ✅ | ⚠️ Partial | UI partial, needs integration |
| **Dual Display** | EOPDisplay* | ✅ | ⚠️ Partial | Design ready, needs DisplayD |
| **Prime Removal** | N/A | N/A | ⏳ Design | Architecture ready |
| **Firehose Removal** | EOPCloud* | ⏳ Design | ⏳ Design | Architecture ready |

### Critical Path

```
Week 1:  TJA → VTSC → NAVD (start)
         ↓      ↓       ↓
Week 2:  LCA → DLAT → DLON (parallel)
         ↓      ↓       ↓
Week 3:  Continue DLAT/DLON → NAVD (finish)
         ↓
Week 4:  MAPD (CRITICAL - blocks MTSC/MSLC)
         ↓
Week 5:  MAPD finish → Start MTSC/MSLC
         ↓
Week 6+: Stereo setup → ELAT/ELON/RCD
```

---

## 🎯 Recommended Immediate Actions

### This Week (Realistic)
1. **TJA Implementation** - 2 hours, modify `longcontrol.py`
   - Add progressive acceleration ramp (0.25→1.2 m/s² over 2s)
   - Use existing EOPTJAEnabled parameter
   
2. **VTSC Implementation** - 1 day, create `vtsc.py`
   - 5-state state machine
   - Use existing EOPVTSCEnabled and EOPTSCTargetLatAccel parameters
   - Integrate into `longitudinal_planner.py`

3. **LCA Enhancements** - 2 days
   - Add nudgeless mode (EOPAutoLaneChange exists)
   - Add delay timer (EOPLaneChangeDelay exists)
   - Add TTC gap evaluation

### Next Week
4. **DLAT Implementation** - 2 days
5. **DLON Implementation** - 3 days

### Week 3-4
6. **MAPD Daemon** - 5 days (critical path for MTSC/MSLC)
7. **NAVD Daemon** - 3 days (can be parallel)

---

## 📝 Document Maintenance

**Last Updated:** 2026-03-15  
**Next Review:** After TJA/VTSC implementation  
**Update Trigger:** Implementation milestones

**Document Status:** ALL design documents are complete and ready for implementation.
