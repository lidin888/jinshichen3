<div align="center" style="text-align: center;">

<h1>EnhancedOpenPilot (EOP)</h1>

<p>
  <b>OpenPilot process model + Autoware vision_pilot AI+rule pipeline on RK3588 (LubanCat5 BTB).</b>
  <br>
  Stereo depth · SceneSeg · OccupancyGrid · optional PCIe accelerator (AX650N / Hailo-8)
</p>

<h3>
  <a href="EOP.md">🚀 Start Here</a>
  <span> · </span>
  <a href="docs/EOP10_simplification_plan.md">Architecture</a>
  <span> · </span>
  <a href="docs/commit_50f87b8_consistency_audit.md">Audit Log</a>
  <span> · </span>
  <a href="docs/INTEGRATION.md">Integration</a>
</h3>

Quick start: `bash launch_openpilot.sh`

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## Hardware Target

**LubanCat5 BTB** (Rockchip RK3588)

| Resource | Spec |
|----------|------|
| CPU | 4×A76 (big) + 4×A55 (little) |
| RAM | 4 GB |
| On-chip NPU | 3 cores × 2 TOPS = 6 TOPS |
| PCIe slot (BTB) | AX650N (72 TOPS) or Hailo-8 (26 TOPS) — optional |
| Cameras | road, wide_road, stereo_left, stereo_right (4× CSI) |
| IMU | LSM6DS3 (accel 104Hz + gyro 104Hz) |
| CAN | can0, can1 (SocketCAN) |

---

## Pipeline Architecture

```
CAMERA CAPTURE (20Hz)
  v4l2d    → road + wide_road              → VisionIPC → modeld
  stereod  → stereo_left + stereo_right    → VisionIPC → gridd

GRIDD — vision layer (like modeld)
  depth_map.py  SGBM stereo → XYZ point cloud           (A76)
  scene_seg.py  SceneSeg    → foreground mask            (NPU Core 1)
  pp_liteseg.py PPLiteSeg   → road mask                  (AX650N only)
  lazy_bev.py   lazy BEV    → gridObjects (20Hz)

PATHD — policy layer (like controlsd)
  track.py      cluster BEV blobs → stable tracked IDs
  predict.py    constant-velocity → trajectory projection
  pathd.py      collision avoidance → enhancedTrajectory → controlsd

MAIN DRIVING MODEL (20Hz, NPU Core 0)
  modeld: road + wide_road → path prediction, lead detection, lanes

NPU CORE ALLOCATION (RK3588 on-chip: 3 cores × 2 TOPS = 6 TOPS)
  Core 0 → modeld      (driving vision network)
  Core 1 → SceneSeg    (foreground segmentation, 20Hz)
  Core 2 → policy model (selfdrived / controlsd)

  PPLiteSeg → PCIe AX650N only (72 TOPS). Disabled without AX650N.
  Without road_mask, LazyBEV uses depth-only corridor detection.

NPU ROUTING (auto-detected via BTB PCIe)
  PCIe AX650N present  →  AX650N (72 TOPS)  [PPLiteSeg + future YOLO]
  PCIe Hailo-8 present →  Hailo-8 (26 TOPS)
  Neither present      →  RK3588 on-chip only (SceneSeg + modeld + policy)
```

---

## Daemons

| Daemon | Role | Cores | Rate |
|--------|------|-------|------|
| `v4l2d` | Capture road + wide_road via V4L2 | A55 | 20 Hz |
| `stereod` | Stereo depth + SceneSeg + OccupancyGrid | A76 | 20 Hz |
| `modeld` | Driving neural network (path/lead/lanes) | A76 + NPU 0+1 | 20 Hz |
| `sensord` | LSM6DS3 accel/gyro poll + RK3588 temp | A55 | 104/2 Hz |
| `socketd` | SocketCAN ↔ cereal bridge (can0, can1) | A55 | always-on |
| `controlsd` | Lateral + longitudinal control | A76 | 100 Hz |
| `pathd` | Path planning (consumes stereoGround) | A76 | 20 Hz |
| `hardwared` | Thermal, power, fan management | A55 | 2 Hz |
| `manager` | Process lifecycle + watchdog | — | always-on |

---

## Key Design Decisions

**OpenPilot process model kept** — VisionIPC, cereal messaging, Ratekeeper, manager are battle-tested. No replacement.

**Autoware vision_pilot pattern** — SceneSeg + OccupancyGrid specialist models solve the distance-gap and bike-cut-in problems that the openpilot driving model alone misses.

**Rule-based safety layer** — OccupancyGrid is deterministic numpy geometry, not a neural network. `drivable_limit_m` triggers emergency braking via pathd; `bikeHazard` triggers lateral adjustment. No black-box decisions on safety-critical paths.

**PCIe optional, not required** — AX650N (72 TOPS) and Hailo-8 (26 TOPS) auto-detected via BTB connector. System runs on on-chip RK3588 NPU (6 TOPS) when no PCIe card present.

**No plate recognition** — `plated` removed. License plate overlay/debug is not part of this pipeline.

**No map daemon** — `mapd` is not included. Navigation planning is handled via stereo + OccupancyGrid geometry.

**RK3588 only** — no PC fallback. `PlatformRegistry.create()` will raise if not on RK3588. Dev/CI testing requires actual hardware or an RK3588 emulation environment.

---

## Getting Started

### Requirements
1. **Hardware:** LubanCat5 BTB with RK3588
2. **Vehicle:** Supported car from [docs/CARS.md](docs/CARS.md)
3. **Interface:** Compatible CAN gateway

### First Run
```bash
# Initialize submodules
git submodule update --init

# Build
scons -j$(nproc)

# Launch
bash launch_openpilot.sh
```

### Stereo Calibration
Run factory calibration before first use:
```bash
python tools/factory_calibration/calibrate_stereo.py
# Generates /data/calibration/ files used by stereod
```

---

## Branch

**`EOP10`** — production branch, LubanCat5 BTB target only.

See [`docs/EOP10_simplification_plan.md`](docs/EOP10_simplification_plan.md) for full architecture and implementation log.

---

<details>
<summary>Legal Disclaimer & Privacy</summary>

EnhancedOpenPilot is released under the MIT license. Portions of the code are derived from original openpilot.

Any user of this software shall indemnify and hold harmless Comma.ai, Inc. and its directors, officers, employees, agents, stockholders, affiliates, stockholders, and customers from and against all allegations, claims, actions, suits, demands, damages, liabilities, obligations, losses, settlements, judgments, costs and expenses which arise out of, relate to or result from any use of this software by user.

**THIS IS ALPHA QUALITY SOFTWARE FOR RESEARCH PURPOSES ONLY. THIS IS NOT A PRODUCT. YOU ARE RESPONSIBLE FOR COMPLYING WITH LOCAL LAWS. NO WARRANTY EXPRESSED OR IMPLIED.**

By default, EOP logs data for model training. Users can disable data collection in settings. Road cameras, vehicle data, and internal sensors are logged. Driver cameras are opt-in. No microphone is utilized on EOP hardware.
</details>
