# EnhancedOpenPilot (EOP)

**Hardware:** LubanCat5 BTB (RK3588, 4-camera) | **Premium:** RK3576 (5-camera + telephoto) | **Base:** openpilot | **Branch:** EOP10

---

## Pipeline

```
CAMERA CAPTURE — v4l2d (20 Hz)
  Dynamic discovery via sysfs (sensor-aware: OX03C10, GC4653)
  V4L2 MPLANE + zero-copy DMA-BUF (system heaps)
  road + wide_road  → VisionIPC "camerad" → modeld
  stereo_left  (id=4) → VisionIPC "stereod" → gridd (depth only)
  stereo_right (id=5) → VisionIPC "stereod" → gridd (seg + YOLO)
```

**GRIDD** — vision layer  (selfdrive/gridd/)
- `gridd.py`      SGBM stereo → XYZ point cloud              CPU A76
- `scene_seg.py`  SceneSeg    → foreground mask               NPU Core 1
- `pp_liteseg.py` PP-LiteSeg  → road mask + boundaries        NPU Core 1
- `yolo_objdet.py` YOLO-nano  → object types (road camera)    NPU Core 2
- `yolo_objdet.py` YOLO-nano  → object types (stereo_right)   NPU Core 2
- `lazy_bev.py`   lazy BEV    → gridObjects                   20 Hz

Publishes: `gridObjects`, `stereoGround`
- stereoGround carries: bikeHazard, drivableLimitM, occupancyDetected,
  leftBoundary[7], rightBoundary[7] at [0,5,10,15,20,25,30]m

**PATHD** — policy layer  (selfdrive/pathd/)
- `track.py`    BEV blobs → stable tracked IDs
- `predict.py`  constant-velocity → 3s projection
- `pathd.py`    collision avoidance → enhancedTrajectory

Safety stack (in order):
1. Layer 1a: groundd road edges (groundd not implemented — pass-through)
2. Layer 1b: stereoGround.leftBoundary/rightBoundary (active)
3. Layer 2:  gridObjects occupancy grid collision
4. Layer 3:  lane line warning (modelV2)

Subscribes: gridObjects, stereoGround, drivingModelData, carState

**MODELD** — driving NN  (selfdrive/modeld/)
- road + wide_road → path, lead detection, lanes
- Publishes: modelV2, drivingModelData

**CONTROLSD** — control loop (selfdrive/controls/)
- Subscribes enhancedTrajectory from pathd
- EOP override: critical → accel cap -3.0 m/s²; warning → accel cap from speedAdjustment
- Publishes: carControl, controlsState (100 Hz)

---

## Tiered Vision Architecture

EOP is designed to scale across different hardware grades by separating features based on their camera dependencies.

### 1. Core Vision (Road/Wide 8mm Only)
These baseline features are available on all RK3588 hardware grades.

| Feature | Description | Priority | Status | Doc |
|---------|-------------|----------|--------|-----|
| **ALCC** | Always Lane Centering Control - baseline lateral | P0 | ✅ Done | [ALCC.md](./controllers/core/ALCC.md) |
| **TJA** | Traffic Jam Assist - smooth stop-and-go acceleration | P1 | 🏗️ Ready | [TJA.md](./controllers/core/TJA.md) |
| **VTSC** | Vision Turn Speed Control - curve slowing (0-250m) | P2 | 🏗️ Ready | [VTSC.md](./controllers/core/VTSC.md) |
| **LCA** | Lane Change Assist - nudgeless auto-lane-change | P3 | 🏗️ Ready | [LCA.md](./controllers/core/LCA.md) |
| **DLAT** | Dynamic Lateral - Laneful/Laneless switching | P4 | 🏗️ Ready | [DLAT.md](./controllers/core/DLAT.md) |
| **DLON** | Dynamic Longitudinal - Chill/Experimental switching | P5 | 🏗️ Ready | [DLON.md](./controllers/core/DLON.md) |
| **MTSC** | Map Turn Speed Control - OSM-based slowing (250-500m) | P6 | ⏸️ Blocked | [MTSC.md](./controllers/core/MTSC.md) |
| **MSLC** | Map Speed Limit Control - OSM speed limit compliance | P7 | ⏸️ Blocked | [MSLC.md](./controllers/core/MSLC.md) |
| **SOC** | Smart Offset Controller - truck nudge | P8 | 🏗️ Design | [SOC.md](./controllers/core/SOC.md) |
| **RED** | Road Edge Detection - laneless guardrail | P9 | 🏗️ Design | [RED.md](./controllers/core/RED.md) |

**Reference Forks:** FrogPilot, sunnypilot, dragonpilot  
**Full Index:** [CORE_FEATURES_INDEX.md](./features/CORE_FEATURES_INDEX.md)

### 2. Enhanced Vision (Stereo Pipeline)
Requires dual-CSI hardware sync and additional NPU compute.

| Feature | Description | Status | Doc |
|---------|-------------|--------|-----|
| **GRIDD** | Occupancy grid mapping and BEV projection | ✅ Done | [GRIDD.md](./daemons/enhanced/GRIDD.md) |
| **PATHD** | Policy daemon with ELAT/ELON stereo-enhanced controllers | ✅ Done | [PATHD.md](./daemons/enhanced/PATHD.md) |
| **RECORDD** | 2K high-resolution DVR recording from stereo | ✅ Done | [RECORDD.md](./daemons/enhanced/RECORDD.md) |
| **ELAT** | Enhanced Lateral Controller - stereo obstacle avoidance | ⏸️ Blocked | [ELAT.md](./controllers/enhanced/ELAT.md) |
| **ELON** | Enhanced Longitudinal Controller - surface-aware speed | ⏸️ Blocked | [ELON.md](./controllers/enhanced/ELON.md) |
| **RCD** | Road Condition Detection - wet/snow/ice detection | ⏸️ Blocked | [RCD.md](./controllers/enhanced/RCD.md) |
| **AEB** | Automatic Emergency Braking (urban-focused, 0-50m) | ⏸️ Blocked | [AEB.md](./controllers/enhanced/AEB.md) |

**Full Index:** [ENHANCED_FEATURES_INDEX.md](./features/ENHANCED_FEATURES_INDEX.md)

---

## NPU Core Allocation (RK3588: 3 cores × 2 TOPS = 6 TOPS)

| Core | Models | Camera | TOPS | Free |
|------|--------|--------|------|------|
| 0 | driving_vision | road | 2.0 | 0 ❌ |
| 1 | SceneSeg (1.0) + PP-LiteSeg (0.5) | stereo_left | 1.5 | 0.5 ✅ |
| 2 | Policy (0.5) + YOLO-road (0.4) + YOLO-stereo_right (0.4) | road + stereo_right | 1.3 | 0.7 ✅ |

**Total: 4.8 / 6.0 TOPS (80% utilized). No PCIe accelerator required.**

Core 2 frame budget: Policy 5ms → YOLO-road 8ms → YOLO-stereo_right 8ms = **21 ms of 50 ms** ✅

Optional AX650N PCIe (72 TOPS): unlocks higher-resolution models and pothole/blindspot detection.

---

## CPU Core Allocation (BSP Best Practice)

Following RK3588 BSP guidelines:

| Cores | Type | Processes |
|-------|------|-----------|
| **A76 (0-3)** | Big Cores | **All ADAS functions**: v4l2d, modeld, gridd, pathd, controlsd |
| **A55 (4-7)** | Little Cores | **Driver/I/O only**: sensord, socketd, pigeond, hardwared, ui, mapd, navd |

**Principle:** Keep A55 free for system/driver functions. Don't spread ADAS across little cores.

---

## Naming Conventions

See [NAMING_CONVENTIONS.md](./NAMING_CONVENTIONS.md) for detailed file, class, and process naming standards.

Quick reference:
- **Daemons**: Files end with `d` (`pathd.py`), classes end with `D` (`PathD`)
- **Controllers**: `<feature>.py` classes (e.g., `VTSC`, `DLAT`)
- **UI/Utilities**: No `d` suffix (`ui.py`, `deleter.py`)
- **Docs**: Daemon docs in `ALL_CAPS_D.md`, controllers in `ALL_CAPS.md`

---

## Daemon Reference

| Daemon | Role | Rate | Doc |
|--------|------|------|-----|
| `v4l2d` | All camera capture (dynamic discovery, MPLANE) | 20 Hz | [V4L2D.md](./daemons/core/V4L2D.md) |
| `tripd` | Trip statistics (distance, time, engagement) | 20 Hz | [TRIPD.md](./daemons/core/TRIPD.md) |
| `modeld` | Driving NN (vision + policy) — NPU 0 + 2 | 20 Hz | [MODELD.md](./daemons/core/MODELD.md) |
| `gridd` | Depth + SceneSeg + PP-LiteSeg + Dual YOLO + BEV — NPU 1 + 2 | 20 Hz | [GRIDD.md](./daemons/enhanced/GRIDD.md) |
| `pathd` | Track + predict + collision avoidance | 20 Hz | [PATHD.md](./daemons/enhanced/PATHD.md) |
| `controlsd` | Lateral + longitudinal control + EOP accel override | 100 Hz | — |
| `sensord` | LSM6DS3 accel/gyro (104 Hz) + RK3588 temp (2 Hz) | — | [SENSORD.md](./daemons/core/SENSORD.md) |
| `socketd` | SocketCAN can0/can1 ↔ cereal | always-on | [SOCKETD.md](./daemons/core/SOCKETD.md) |
| `hardwared` | Thermal, power, fan | 2 Hz | [HARDWARED.md](./daemons/core/HARDWARED.md) |
| `bluetoothd` | BLE GATT: ELM327 + telemetry | always-on | [BLUETOOTHD.md](./daemons/core/BLUETOOTHD.md) |
| `tripd` | Trip statistics tracking | 1 Hz | [TRIPD.md](./daemons/core/TRIPD.md) |
| `recordd` | DVR ring-buffer recording from stereo_right | always-on | [RECORDD.md](./daemons/enhanced/RECORDD.md) |
| `pigeond` | GPS (ublox NEO-M8U) — UDR + high-rate HNR | always-on | [PIGEOND.md](./daemons/core/PIGEOND.md) |
| `navd` | Mobile App Navigation bridge (HERE/Mapbox) | always-on | [NAVD.md](./daemons/core/NAVD.md) |
| `mapd` | OSM Curve Geometry provider | 1 Hz | [MAPD.md](./daemons/core/MAPD.md) |

---

## EOP Parameters (`common/params_keys.h`)

| Key | Default | Purpose |
|-----|---------|---------|
| `EOPStereoEnabled` | 1 | Stereo vision pipeline |
| `EOPGridEnabled` | 1 | BEV occupancy grid |
| `EOPLatALCC` | 1 | Lateral ALCC offset |
| `EOPLatRoadEdgeDetection` | 1 | Road edge detection |
| `EOPLCAEnabled` | 1 | Lane change assist |
| `EOPDLPCurvesEnabled` | 1 | DLat curves |
| `EOPDLatMode` | Auto | Dynamic Lateral strategy |
| `EOPALCCAllowAlways` | 0 | ALCC unconditional |
| `EOPALCCHoldAtStandstill` | 0 | ALCC at stop |
| `EOPVTSCEnabled` | 0 | Vision turn speed control (0-250m) |
| `EOPMTSCEnabled` | 0 | Map turn speed control (250-500m) |
| `EOPMSLCEnabled` | 0 | Map speed limit control |
| `EOPTSCTargetLatAccel` | 1.8 | TSC comfort threshold (m/s²) |
| `EOPDLonEnabled` | 0 | Dynamic Longitudinal profile |
| `EOPDLonMode` | Chill | DLon personality mode |
| `EOPTJAEnabled` | 0 | Traffic Jam Assist toggle |
| `EOPTJAMaxHoldMinutes` | 3 | TJA max hold at standstill |
| `EOPMapdEnabled` | 0 | Background MAPD service |
| `EOPNavEnabled` | 0 | Mobile App Navigation bridge |
| `EOPNavSource` | None | Navigation SDK (HERE/Mapbox) |
| `EOPBluetoothCANInterface` | can0 | SocketCAN for BLE/OBD2 |
| `EOPRecordEnabled` | 1 | DVR on/off |
| `EOPRecordDurationMin` | 5 | Ring buffer depth (min) |
| `EOPRecordSnapOnCrash` | 1 | Auto-snap on exit |
| `EOPRecordSnap` | 0 | Manual snap trigger |
| `EOPTripTotalDistance` | 0.0 | Lifetime total distance (meters) |
| `EOPTripTotalDrives` | 0 | Lifetime total drives count |
| `EOPTripUptimeOnroad` | 0.0 | Lifetime onroad time (seconds) |
| `EOPTripLifetimeEngagementRatio` | 0.0 | Lifetime engagement percentage |
| `EOPELATEnabled` | 1 | Enhanced lateral controller |
| `EOPELONEnabled` | 1 | Enhanced longitudinal controller |
| `EOPRCDEnabled` | 1 | Road condition detection |
| `EOPAEBEnabled` | 1 | Automatic emergency braking |

---

## BLE Services

### ELM327 (Nordic UART Service, NUS)
RX write → AT commands or OBD2 hex (`0101`, `0902`, `03`).
TX notify → ELM327 ASCII response. Full ISO 15765-2 multi-frame (VIN, DTCs).
CAN interface: `Params("EOPBluetoothCANInterface")` (default `can0`).

### Telemetry (EOP custom)
Service UUID `12345678-1234-5678-1234-56789abcdef0`.
Notify 2 Hz: `{"v":14.5,"e":1,"a":0.2,"s":0}` — vEgo m/s, engaged, aEgo m/s², alertStatus.

### Navigation (NAVD)
Service UUID `12345678-1234-5678-1234-56789abcdef1`.
Characteristics: NAV_ROUTE, NAV_INSTRUCTION for mobile app bridge.

---

## Tracking Status (as of 2026-03-15)

| Feature / Daemon | Status | Implementation Reference |
|------------------|--------|--------------------------|
| **v4l2d** (Capture) | ✅ Done | `system/v4l2d/v4l2d.py` |
| **gridd** (Perception) | ✅ Done | `selfdrive/gridd/gridd.py` |
| **pathd** (Policy) | ✅ Done | `selfdrive/pathd/pathd.py` |
| **modeld** (Driving) | ✅ Done | `selfdrive/modeld/modeld.py` |
| **socketd** (CAN) | ✅ Done | `system/socketd/socketd.py` |
| **pigeond** (GPS) | ✅ Done | `system/ubloxd/pigeond.py` |
| **bluetoothd** (BLE) | ✅ Done | `system/bluetoothd/bluetoothd.py` |
| **recordd** (DVR) | ✅ Done | `selfdrive/recordd/recordd.py` |
| **hardwared** (Thermal) | ✅ Done | `system/hardware/hardwared.py` |
| **tripd** (Statistics) | 🏗️ Architecture | `selfdrive/tripd/tripd.py` |
| **NPU Allocation** | ✅ Done | `selfdrive/modeld/runners/rknn_runner.py` |
| **ALCC** | ✅ Done | `selfdrive/controls/controlsd.py` |
| **TJA** | 🏗️ Ready | `selfdrive/controls/lib/longcontrol.py` |
| **VTSC** | 🏗️ Ready | `selfdrive/controls/lib/vtsc.py` |
| **LCA** | 🏗️ Ready | modifications to `desire_helper.py` and `lane_change.py` |
| **DLAT** | 🏗️ Ready | `selfdrive/controls/lib/dlat.py` |
| **DLON** | 🏗️ Ready | `selfdrive/controls/lib/dlon.py` |
| **MTSC** | ⏸️ Blocked | `selfdrive/controls/` (needs MAPD) |
| **MSLC** | ⏸️ Blocked | `selfdrive/controls/` (needs MAPD) |
| **SOC** | 🏗️ Design | `selfdrive/pathd/soc.py` |
| **RED** | 🏗️ Design | `selfdrive/controls/lib/red.py` |
| **ELAT** | ⏸️ Blocked | `selfdrive/pathd/elat.py` (PathD module) |
| **ELON** | ⏸️ Blocked | `selfdrive/pathd/elon.py` (PathD module) |
| **RCD** | ⏸️ Blocked | `selfdrive/pathd/rcd.py` (PathD module) |
| **AEB** | ⏸️ Blocked | `selfdrive/controls/lib/aeb.py` |
| **MAPD** | 🏗️ Architecture | `system/mapd/mapdd.py` |
| **NAVD** | 🏗️ Architecture | `system/navd/navdd.py` |

---

## Integration with Stock Vehicle Features

EOP replaces certain stock vehicle features while preserving others:

### Replaced Features (when EOP is engaged)
- **Stock Lane Keep Assist (LKA)** → Replaced by EOP ALC/ALCC
- **Stock Lane Departure Warning (LDW)** → Replaced by EOP LDW
- **Stock ACC** → Replaced by EOP longitudinal control (on supported cars)

### Preserved Stock Features
EOP preserves all other vehicle safety features:
- Stock FCW (EOP FCW operates in addition)
- Stock AEB (automated emergency braking)
- Auto high-beam
- Blind spot warning (BSM)¹
- Side collision warning

¹ **Note:** EOP LCA uses stock BSM signals from vehicle CAN. No side cameras for true blind spot monitoring.

### EOP-Specific Feature Integration

| EOP Feature | Stock System Interaction |
|-------------|-------------------------|
| **ALCC** | Replaces stock LKA when engaged; works with stock BSM |
| **LCA** | Uses stock BSM CAN signals for gap check |
| **VTSC/MTSC** | Modifies EOP target speed, respects stock ACC limits |
| **TJA** | Smooths EOP longitudinal control at low speeds |
| **AEB** | Parallel to stock AEB; EOP AEB is stereo-based, stock is radar-based |

---

## Platform Expansion: RK3576 Premium

EOP scales to next-generation Rockchip platforms:

| Platform | NPU | Display | Camera | Stereo | Use Case |
|----------|-----|---------|--------|--------|----------|
| **RK3588** (Current) | 6 TOPS | 7-inch 1024x600 | 4× OX03C10 (8mm) | **80mm** | Full-featured ADAS |
| **RK3576** (Premium) | 6 TOPS | 9.3-inch 1600x600 | **5× OX03C10 (8mm + 16mm)** | **160mm** | **Long-range highway** |

### RK3576 Premium Highlights

- **Same NPU (6 TOPS)**: Full EOP features + long-range model
- **5th Camera (16mm telephoto)**: ~20° FOV, long-range detection 30-300m
- **Wider Stereo (160mm)**: 2× depth accuracy vs 80mm on RK3588
- **Dual-Model Architecture**: Standard model (0-150m) + Long-range model (150-300m)
- **Ultrawide Display**: 9.3-inch 1600x600 with long-range preview bar
- **Enhanced VTSC**: 500m curve detection vs 250m on RK3588

### Long-Range Benefits

```
Standard (RK3588, 0-150m):    Premium (RK3576, 0-300m):
┌─────────────────────┐       ┌───────────────────────────────────┐
│ [Lead] 80m          │       │ [Lead] 80m  [Lead] 250m          │
│                     │       │                                   │
│ [Curve] visible     │       │ [Curve] 150m  [Curve] 300m       │
│                     │       │                      [Traffic]    │
│ My Car              │       │ My Car                            │
└─────────────────────┘       └───────────────────────────────────┘

Result: 2.7× detection range, earlier planning, smoother driving
```

See [RK3576_PLATFORM.md](./hardware/RK3576_PLATFORM.md) for detailed design.

---

## Document Index

| Document | Purpose |
|----------|---------|
| [DESIGN_STATUS.md](./DESIGN_STATUS.md) | Comprehensive status of all 46 components |
| [NEXT_ACTIONS.md](./NEXT_ACTIONS.md) | Implementation priority and timeline |
| [STRATEGY.md](./STRATEGY.md) | Reference fork analysis and roadmap |
| [EOP_DESIGN_CROSS_CHECK.md](./EOP_DESIGN_CROSS_CHECK.md) | Detailed feature comparison |
| [NAMING_CONVENTIONS.md](./NAMING_CONVENTIONS.md) | Coding standards |
