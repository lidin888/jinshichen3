# NagasPilot vs EOP10 Feature Comparison

> **Generated:** 2026-03-18
> **Purpose:** Audit which NagasPilot features made it into EOP10, which were transformed, and what is still missing.

---

## Summary

| Category | NagasPilot | EOP10 | Gap |
|----------|------------|-------|-----|
| Hardware HAL | ❌ None | ✅ RK3588 + RK3576 + PCIe | EOP10 added |
| Camera capture | ❌ None | ✅ v4l2d | EOP10 added |
| CAN bridge | ❌ None | ✅ socketd | EOP10 added |
| Stereo depth | ❌ None | ✅ gridd | EOP10 added |
| Trajectory daemon | ❌ None | ✅ pathd | EOP10 added |
| NPU inference | ❌ None | ✅ modeld (RKNN) | EOP10 added |
| Trip statistics | ✅ np_trip_controller.py | ✅ tripd daemon | **Transformed** |
| Lane profile control | ✅ np_dlp_controller.py | ✅ dlat.py | **Transformed** |
| E2E mode switching | ✅ np_dem_controller.py | ✅ dlon.py | **Transformed** (simpler) |
| Turn speed control | ✅ np_tsc_controller.py (unified) | ✅ vtsc.py + mtsc.py (split) | **Transformed** |
| Road edge detection | ✅ road_edge_detector.py | ✅ red.py | **Transformed** |
| Map data | ✅ np_mapd (pfeiferj binary) | ✅ system/mapd (custom OSM) | **Transformed** |
| Speed limits | ✅ np_mapd_extractor.py | ✅ mslc.py | **Transformed** |
| LCA | ✅ np_lca_controller.py | ✅ desire_helper.py | **Transformed** |
| ALCC | ✅ np_alcc_controller.py | ✅ controlsd.py (inline) | **Transformed** |
| TJA | ❌ None | ✅ longcontrol.py | EOP10 added |
| Navigation | ❌ None | ✅ navd | EOP10 added |
| **GPIO Beeper** | ✅ np_beep_controller.py | ✅ system/beepd/beepd.py | **FIXED 2026-03-18** |
| **Car Adaptive Tuning** | ✅ np_cat_controller.py | ✅ selfdrive/controls/lib/cat.py | **FIXED 2026-03-18** |
| **MAPD not registered** | N/A (binary manager) | ✅ Added to process_config.py | **FIXED 2026-03-18** |
| **TSC self-calibration** | ✅ np_tsc_controller.py | ✅ vtsc.py _calibrate() | **FIXED 2026-03-18** |
| **Speed limit alerts** | ✅ np_mapd_alerts.py | ✅ mslc.py EOPMSLCAlert | **FIXED 2026-03-18** |

---

## NagasPilot Feature Inventory

These were the custom features in the `nagaspilot/` folder on the `nagaspilot` branch:

### Controllers (`nagaspilot/selfdrive/controls/lib/`)

| File | Class | Purpose |
|------|-------|---------|
| `np_alcc_controller.py` | `DLPBrakeResponse` + extends DLP | MADS-style always-on lane centering |
| `np_beep_controller.py` | `NpBeepController` | GPIO beeper alerts (pin 42) |
| `np_cat_controller.py` | `NpCatController` | Adaptive steer ratio / stiffness learning |
| `np_dem_controller.py` | `NpDemController` | Kalman-filtered Dynamic Experimental Mode |
| `np_dlp_controller.py` | `NpDlpController` | Unified lane profile (Laneful/Laneless/LCA) |
| `np_lca_controller.py` | `NpLcaController` | 4-state LCA (NUDGE/AUTO_DELAY/AUTO_INSTANT) |
| `np_trip_controller.py` | `NpTripController` | Trip stats backend (1 Hz, FrogPilot pattern) |
| `np_tsc_controller.py` | `NpTscController` | Unified TSC: VTSC + MTSC + self-calibration |
| `road_edge_detector.py` | `RoadEdgeDetector` | Vision road edge probability (dragonpilot-based) |

### Map System (`nagaspilot/selfdrive/mapd/`)

| File | Purpose |
|------|---------|
| `np_mapd_manager.py` | Downloads pfeiferj/mapd binary from GitHub releases |
| `np_mapd_extractor.py` | Parses OSM data from the binary output |
| `np_mapd_alerts.py` | Speed limit / map-based driver alerts |
| `np_mapd_updater.py` | Periodic map tile refresh |

---

## EOP10 Feature Inventory

New features and equivalents in EOP10 that did **not** exist in NagasPilot:

### Hardware Layer (`common/hardware/`)

| Path | Purpose |
|------|---------|
| `rk3588/` | Full HAL: V4L2 cameras, NPU, GPIO, GPS, storage, watchdog |
| `rk3576/` | Premium HAL: 5-camera array, telephoto, ultra-wide |
| `pcie/axcl.py` | AX650N PCIe accelerator (72 TOPS) |
| `pcie/hailo.py` | Hailo-8 PCIe accelerator (26 TOPS) |

### New Daemons

| Process | Registration | Rate | Purpose |
|---------|-------------|------|---------|
| `system/v4l2d/v4l2d.py` | `camerad` | 20 Hz | V4L2 camera capture (replaces comma camerad) |
| `system/socketd/socketd.py` | `socketd` | always | SocketCAN bridge (replaces panda) |
| `system/navd/navd.py` | `navd` | always | BLE navigation from mobile device |
| `selfdrive/gridd/gridd.py` | `gridd` | 20 Hz | Stereo depth + SceneSeg + YOLO occupancy |
| `selfdrive/pathd/pathd.py` | `pathd` | 20 Hz | Emergency collision avoidance + grid fusion |
| `selfdrive/tripd/tripd.py` | `tripd` | onroad | Trip statistics (evolved from np_trip_controller) |

### Core Controllers (`selfdrive/controls/lib/`)

| File | Class | EOP10 Equivalent | NagasPilot Equivalent |
|------|-------|------------------|-----------------------|
| `dlat.py` | `DLAT` | DLAT | `np_dlp_controller.py` (DLP) |
| `dlon.py` | `DLON` | DLON | `np_dem_controller.py` (DEM) |
| `vtsc.py` | `VTSC` | VTSC (vision only) | Part of `np_tsc_controller.py` |
| `mtsc.py` | `MTSC` | MTSC (map, 250-500m) | Part of `np_tsc_controller.py` |
| `mslc.py` | `MSLC` | Map speed limits | `np_mapd_extractor.py` partial |
| `red.py` | `RED` | Road edge detection | `road_edge_detector.py` |

### Controllers Integrated into Stock Files

| Stock File | EOP10 Feature | NagasPilot Equivalent |
|------------|---------------|-----------------------|
| `longcontrol.py` | TJA (Traffic Jam Assist) | None — new in EOP10 |
| `desire_helper.py` | LCA (gap eval, BSM, auto lane change) | `np_lca_controller.py` |
| `controlsd.py` | ALCC + DLAT + RED integration | `np_alcc_controller.py` + `np_dlp_controller.py` |
| `longitudinal_planner.py` | VTSC + MTSC + MSLC + DLON | `np_tsc_controller.py` + `np_dem_controller.py` |

### Custom Map Daemon (`system/mapd/`)

EOP10 replaced the nagaspilot binary-manager approach with a fully custom implementation:

| File | Purpose |
|------|---------|
| `mapd.py` | OSM tile daemon (2km tiles, SQLite cache) |
| `geohash_cache.py` | Geohash-based SQLite tile cache |
| `osm_client.py` | Overpass API client |
| `curvature_calc.py` | Curve geometry math |

---

## Gap Analysis

### 1. GPIO Beeper — `EOPDeviceBeep` param exists, no code

- **NagasPilot had:** `NpBeepController` using GPIO pin 42 for audio alerts
- **EOP10 status:** `EOPDeviceBeep` param is registered in `params_keys.h` but no daemon, no controller file, no process registration
- **Action needed:** Create `system/beepd/beepd.py` or integrate into `soundd.py`

### 2. Car Adaptive Tuning (CAT) — completely absent

- **NagasPilot had:** `NpCatController` — learns steer ratio / stiffness factor from `liveParameters`, applies confidence-filtered corrections
- **EOP10 status:** No equivalent. `torqued` and `paramsd` handle parameter learning at the openpilot level but there is no EOP-level adaptive tuning layer
- **Action needed:** Decide whether to port `np_cat_controller.py` as `selfdrive/controls/lib/cat.py`

### 3. MAPD Not Registered in process_config.py

- **NagasPilot had:** External binary manager (`np_mapd_manager.py`) downloading pfeiferj/mapd
- **EOP10 status:** Custom `system/mapd/mapd.py` exists with full implementation but **is not registered** in `system/manager/process_config.py`
- **Impact:** MTSC and MSLC will never receive `mapData` messages — those controllers will silently do nothing
- **Action needed:** Add `PythonProcess("mapd", "system.mapd.mapd", always_run)` to `process_config.py`

### 4. DEM vs DLON Architecture Differences

- **NagasPilot `np_dem_controller.py`:** Full Kalman-style filtering, deque-based confidence scoring, multi-trigger evaluation (braking, traffic, curvature, stops)
- **EOP10 `dlon.py`:** Simpler `ModeTransitionManager` with confidence floats and timeout-based hysteresis
- **Status:** DLON covers the same use case but is intentionally simpler. Not a hard gap but awareness item.

### 5. DLP vs DLAT Architecture Differences

- **NagasPilot `np_dlp_controller.py`:** Unified Laneful/Laneless/LCA in one state machine (DLPMode), also managed lane changes
- **EOP10 `dlat.py`:** Only manages Laneful ↔ Laneless switching; LCA is in `desire_helper.py` separately
- **Status:** Split is cleaner. Not a gap — architectural decision.

### 6. TSC Fusion — Self-calibration missing

- **NagasPilot `np_tsc_controller.py`:** Self-calibrating lateral acceleration learning — learns `target_lat_accel` from actual driving, stores in Params
- **EOP10:** VTSC and MTSC use a fixed `EOPTSCTargetLatAccel` param (default 1.8 m/s²)
- **Action needed (optional):** Port the self-calibration loop from `np_tsc_controller.py` into `vtsc.py` or a shared calibration module

### 7. Map Alerts — Speed limit visual alerts

- **NagasPilot `np_mapd_alerts.py`:** Dedicated alert messages for speed limit changes and camera zones
- **EOP10:** MSLC applies speed limits silently; no alert messages when speed limit changes
- **Action needed (optional):** Add alert messaging to `mslc.py` or `mapd.py`

---

## EOP10 Features Not in NagasPilot (New Additions)

These features are entirely new in EOP10 with no NagasPilot equivalent:

| Feature | File | Description |
|---------|------|-------------|
| RK3588 HAL | `common/hardware/rk3588/` | Full hardware abstraction layer |
| RK3576 HAL | `common/hardware/rk3576/` | Premium 5-camera platform |
| PCIe Accelerators | `common/hardware/pcie/` | AX650N (72 TOPS) + Hailo-8 (26 TOPS) |
| V4L2 Camera Daemon | `system/v4l2d/` | Replaces comma's camerad entirely |
| SocketCAN Bridge | `system/socketd/` | Replaces panda USB CAN |
| NPU Inference | `selfdrive/modeld/runners/rknn_runner.py` | RKNN3 model inference |
| Stereo Grid Daemon | `selfdrive/gridd/` | Depth + SceneSeg + YOLO BEV grid |
| Collision Avoidance | `selfdrive/pathd/` | Emergency braking from grid objects |
| SOC Controller | `selfdrive/pathd/soc.py` | Closing-speed lateral offset |
| BLE Navigation | `system/navd/` | Mobile app navigation via BLE GATT |
| TJA | `selfdrive/controls/lib/longcontrol.py` | Traffic jam progressive ramp |
| Custom OSM Stack | `system/mapd/` | No external binary dependency |

---

## Action Items

| Priority | Issue | File | Action | Status |
|----------|-------|------|--------|--------|
| 🔴 **P0** | MAPD not in process_config | `system/manager/process_config.py` | Add `PythonProcess("mapd", ...)` | ✅ **FIXED 2026-03-18** |
| 🟡 **P1** | GPIO beeper no code | `system/beepd/beepd.py` | Created BeepD daemon with RK3588 GPIO HAL | ✅ **FIXED 2026-03-18** |
| 🟡 **P1** | CAT not ported | `selfdrive/controls/lib/cat.py` | Ported as `CAT` class with EOP param naming | ✅ **FIXED 2026-03-18** |
| 🟢 **P2** | TSC self-calibration missing | `vtsc.py` | Added `_calibrate()` + `FirstOrderFilter` self-learning loop | ✅ **FIXED 2026-03-18** |
| 🟢 **P2** | Speed limit alerts missing | `mslc.py` | Writes `EOPMSLCAlert` param on limit changes ≥10 km/h | ✅ **FIXED 2026-03-18** |
| 🟡 **P1** | CAT UI toggles missing | `eop_panel.cc` | Add `EOPCATEnabled` / `EOPCATManualSREnabled` to settings panel | ✅ **FIXED 2026-03-18** |

---

## Architecture Philosophy Differences

| Aspect | NagasPilot | EOP10 |
|--------|------------|-------|
| File naming | `np_` prefix, loose in `nagaspilot/` folder | EOP naming, integrated into main tree |
| TSC approach | Unified fusion in one class | Split VTSC / MTSC (cleaner separation) |
| Map data | Download pfeiferj binary at runtime | Custom OSM stack, no external dependency |
| Lane control | DLP unified (lane + LCA in one state machine) | DLAT (lateral only) + LCA separate |
| Beeper | Dedicated GPIO controller | Param exists, implementation missing |
| Hardware | Assumes comma hardware available | Full replacement HAL for RK3588/RK3576 |

---

*Cross-reference: [IMPLEMENTATION_STATUS.md](./IMPLEMENTATION_STATUS.md) | [OVERVIEW.md](./OVERVIEW.md)*
