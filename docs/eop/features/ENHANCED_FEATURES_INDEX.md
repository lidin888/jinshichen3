# EOP Enhanced Vision Features - Implementation Index

> **Document Purpose:** Index for EOP Enhanced Vision features requiring stereo pipeline  
> **Hardware Requirement:** Dual-CSI stereo cameras (stereo_left + stereo_right)  
> **Stereo Specs:** 3.6mm focal length, 80mm baseline, ~80m effective range  
> **Last Updated:** 2026-03-15

---

## Overview

Enhanced Vision features require the **stereo pipeline** for 3D depth perception. Due to hardware specs (3.6mm lens, 80mm baseline), stereo depth is only reliable **0-80 meters**.

---

## Hardware Specifications

| Camera | Focal Length | FOV | Purpose | Effective Range |
|--------|--------------|-----|---------|-----------------|
| **Road** | 8mm | 35° | Primary driving | 0-150m |
| **Wide** | 1.7mm | 120° | Lane detection | 0-80m |
| **Stereo Left** | **3.6mm** | **110°** | **Depth + Recording** | **0-160m** |
| **Stereo Right** | **3.6mm** | **110°** | **Depth** | **0-160m** |

**Stereo Configuration:**
- **Baseline:** 80mm (distance between stereo cameras)
- **Depth Method:** SGBM (Semi-Global Block Matching)
- **Depth Resolution:** 1280x720 @ 20Hz
- **Depth Accuracy:** ±5% at 10m, ±10% at 50m

**Key Limitation:** Stereo depth only reliable **0-80 meters** - features must account for this.

---

## Essential Enhanced Features

| Priority | Feature | Purpose | Range | Status |
|----------|---------|---------|-------|--------|
| **P1** | **GRIDD** | Perception foundation | 0-100m | ✅ Done |
| **P2** | **RECORDD** | DVR recording (stereo_left) | - | ✅ Done |
| **P3** | [ELAT](../controllers/enhanced/ELAT.md) | Enhanced Lateral Controller | 0-100m | ⏳ In Design |
| **P4** | [ELON](../controllers/enhanced/ELON.md) | Enhanced Longitudinal Controller | 0-100m | ⏳ In Design |
| **P5** | [AEB](../controllers/enhanced/AEB.md) | Automatic Emergency Braking | 0-100m | ⏳ Design |
| **P6** | [TLD](./ADDITIONAL_STEREO_FEATURES.md) | Traffic Light Detection | 0-100m | ⏳ Design |
| **P7** | [RCD](../controllers/enhanced/RCD.md) | Road Condition Detection | 0-100m | ⏳ Design |
| **P4** | **AEB** | Emergency Braking | 0-100m | ⏳ In Design |


---

## Feature Details

### P1: GRIDD (Grid Daemon) ✅ DONE

**Full Name:** Grid Daemon  
**Purpose:** Foundation for all stereo-based features  
**File:** `selfdrive/gridd/gridd.py`  

**Outputs:**
- `gridObjects` - 3D object positions
- `stereoGround` - Road surface geometry
- Depth map for TEC/AEB

**Status:** ✅ Complete

---

### P2: RECORDD (Recording Daemon) ✅ DONE

**Full Name:** Recording Daemon  
**Purpose:** High-resolution DVR from **stereo_left** camera  
**File:** `selfdrive/recordd/recordd.py`  

**Specs:**
- Source: stereo_left (3.6mm, wide FOV)
- Resolution: 1920x1080 @ 30fps
- Codec: H.264 hardware encoding
- Storage: Ring buffer to SD card

**Why stereo_left:** Wide angle captures more context for incident review

**Status:** ✅ Complete

---

### P3: ELAT (Enhanced Lateral Controller) ⏳ IN DESIGN

**Full Name:** Enhanced Lateral Controller  
**Purpose:** Stereo-enhanced lateral control with obstacle avoidance and road boundary awareness  
**Range:** 0-160m (stereo limitation)  
**Location:** Module inside `pathd`

**Key Capabilities:**
- **Lateral Obstacle Avoidance:** Steer around detected objects using stereo depth
- **Road Boundary Awareness:** Use stereo road edges for lateral constraints
- **Lane Keeping Enhancement:** Refine lane position using 3D lane boundaries
- **Comfortable Lane Changes:** Smooth lateral transitions with stereo validation

**Architecture (within PATHD):**
```
┌─────────────────────────────────────────────────────────────────┐
│                      ELAT MODULE (inside PathD)                 │
└─────────────────────────────────────────────────────────────────┘

GRIDD Output
    ├── stereoGround.leftBoundary (3D road edges)
    ├── stereoGround.rightBoundary
    └── gridObjects (3D obstacle positions)
            ↓
    ┌─────────────────┐
    │ Lateral         │ ← Calculate available space
    │ Space Analysis  │   between obstacles/edges
    └────────┬────────┘
             ↓
    ┌─────────────────┐
    │ Obstacle        │ ← Identify lateral threats
    │ Avoidance       │   in path
    │ Planning        │
    └────────┬────────┘
             ↓
    ┌─────────────────┐     ┌─────────────────┐
    │ Lateral Offset  │  →  │ Enhanced        │
    │ Calculation     │     │ Trajectory.y    │
    │ (safety margin) │     │ (lateral path)  │
    └─────────────────┘     └────────┬────────┘
                                     ↓
                          ┌──────────────────────┐
                          │ Inject into          │
                          │ enhancedTrajectory   │
                          │ (PathD output)       │
                          └──────────────────────┘
```

**Integration:**
- Consumes: `stereoGround`, `gridObjects` from GRIDD
- Produces: Lateral trajectory adjustments (y-offsets)
- Works with: DLAT for Laneful/Laneless mode awareness

**Status:** ⏳ In Design

---

### P4: ELON (Enhanced Longitudinal Controller) ⏳ IN DESIGN

**Full Name:** Enhanced Longitudinal Controller  
**Purpose:** Stereo-enhanced longitudinal control with surface-aware speed planning  
**Range:** 0-160m (stereo limitation)  
**Location:** Module inside `pathd`

**Key Capabilities:**
- **Surface Quality Speed Adjustment:** Slow down for rough/bumpy roads
- **Vertical Comfort Control:** Adjust speed for road undulations
- **3D Lead Vehicle Tracking:** More accurate lead distance/speed
- **Hill Gradient Compensation:** Use stereo-derived slope

**Architecture (within PATHD):**
```
┌─────────────────────────────────────────────────────────────────┐
│                      ELON MODULE (inside PathD)                 │
└─────────────────────────────────────────────────────────────────┘

GRIDD Output
    ├── stereoGround (ground plane + depth map)
    ├── stereoGround.elevation_profile
    └── gridObjects (3D lead vehicle positions)
            ↓
    ┌─────────────────┐
    │ Surface         │ ← Analyze road roughness
    │ Roughness       │   (std dev from plane fit)
    │ Analysis        │
    └────────┬────────┘
             ↓
    ┌─────────────────┐
    │ Speed           │ ← Calculate comfort speed
    │ Adjustment      │   based on surface quality
    │ Calculation     │
    └────────┬────────┘
             ↓
    ┌─────────────────┐     ┌─────────────────┐
    │ Elevation       │  →  │ Enhanced        │
    │ Profile         │     │ Trajectory.v    │
    │ (slope aware)   │     │ (speed targets) │
    └─────────────────┘     └────────┬────────┘
                                     ↓
                          ┌──────────────────────┐
                          │ Inject into          │
                          │ enhancedTrajectory   │
                          │ (PathD output)       │
                          └──────────────────────┘
```

**Reaction Time at 50m:**
- 30 m/s (108 km/h) → 1.6s
- 20 m/s (72 km/h) → 2.5s
- 10 m/s (36 km/h) → 5.0s

**Sufficient for:** Smooth speed adjustments, not emergency braking

**Integration:**
- Consumes: `stereoGround`, `gridObjects` from GRIDD
- Produces: Speed adjustments, vertical trajectory (z-offsets)
- Works with: VTSC/MTSC for curve speeds

**Status:** ⏳ In Design

---

### P4: AEB (Automatic Emergency Braking) ⏳ IN DESIGN

**Full Name:** Automatic Emergency Braking  
**Purpose:** Stereo-based forward collision avoidance  
**Range:** 0-80m (RK3588), 0-160m (RK3576)  

**⚠️ CRITICAL LIMITATION:**

| Speed | Stopping Distance (dry) | AEB Range (RK3588) | Effective? |
|-------|------------------------|-------------------|------------|
| 30 km/h | 12m | 80m | ✅ Yes |
| 60 km/h | 36m | 80m | ✅ Yes |
| 100 km/h | 85m | 80m | ⚠️ Marginal |
| 120 km/h | 120m | 160m (RK3576) | ✅ Yes (RK3576 only) |

**Design Constraints:**
- **Urban-focused:** Designed for city/stop-and-go
- **Low-speed AEB:** Effective below ~60 km/h
- **Not highway AEB:** Insufficient range for high speeds
- **Last resort:** Driver braking always takes precedence

**Architecture:**
```
Stereo depth (0-160m)
    ↓
Object detection (from GRIDD)
    ↓
Time-to-collision (TTC) calculation
    ↓
Threat assessment
    ↼
Warning → Pre-brake → AEB activation
```

**Safety Requirements:**
- Extensive false positive testing
- User disable option
- Regulatory compliance review

**Status:** ⏳ In Design (high safety scrutiny required)

---

## Removed/Deprioritized Features

### ❌ PHA (Pothole Avoidance)

**Reason for Removal:**
- No AI model available for pothole detection
- Stereo depth alone cannot reliably classify potholes vs manholes vs drains
- Would require extensive training data and model development

**Alternative:** ELON (Enhanced Longitudinal Controller) handles surface quality including major road defects as part of surface roughness analysis

---

### ❌ Cut-in Detection

**Reason for Removal:**
- Requires reliable detection at >50m for useful warning time
- Stereo only works 0-100m
- At highway speeds, 50m provides only ~1-2s warning
- Use DLon mode switching instead (vision-based prediction)

**Alternative:** Core Vision DLon handles cut-in scenarios via model prediction

### ❌ Object3D (Standalone)

**Reason for Removal:**
- Object tracking already part of GRIDD
- Don't need separate "Object3D" controller
- GRIDD provides `gridObjects` with 3D positions

**Alternative:** Use GRIDD output directly

### ❌ BSM (Blind Spot Monitor)

**Reason for Removal:**
- No side cameras available (only 4 forward cameras)
- Stereo cameras are forward-facing, not side-facing
- Cannot monitor true blind spots (side/rear-quarter)

**Alternative:** Use vehicle's built-in BSM (if available) via CAN

---

## Comparison: Core vs Enhanced Vision

| Capability | Core Vision | Enhanced Vision |
|------------|-------------|-----------------|
| **Lane detection** | ✅ Yes (8mm camera) | ✅ Better with depth |
| **Object detection** | ✅ Yes (2D) | ✅ Yes (3D with depth) |
| **AEB** | ❌ No | ✅ Yes (0-100m only) |

| **Lateral avoidance** | ❌ No | ✅ Yes (ELAT) |
| **Surface speed adjust** | ❌ No | ✅ Yes (ELON) |
| **DVR recording** | ❌ No | ✅ Yes (RECORDD) |

---

## NPU Core Allocation

| Core | Features | TOPS |
|------|----------|------|
| 0 | driving_vision | 2.0 |
| 1 | SceneSeg + PP-LiteSeg + ELAT | 2.0 |
| 2 | Dual YOLO + Policy + AEB/ELON | 1.8 |

**Total:** ~5.8 / 6.0 TOPS (97% utilized)

---

## Implementation Roadmap

### Phase 1: Foundation (Complete)
1. **GRIDD** - ✅ Stereo perception foundation
2. **RECORDD** - ✅ DVR recording

### Phase 2: Stereo Pipeline (Required First)
3. Implement SGBM stereo depth computation
4. Calibrate stereo cameras (3.6mm, 80mm baseline)

### Phase 3: Enhanced Control (Weeks 5-10)
5. **ELAT** - Lateral obstacle avoidance
6. **ELON** - Surface-aware speed control
7. Integration testing with pathd

### Phase 4: Safety (Weeks 11-18)
7. **AEB** - Emergency braking (urban-focused)
8. Extensive safety testing

### Phase 5: Real-World Refinement (Weeks 19-24)
9. Field testing and parameter tuning

---

## Related Documents

- [CORE_FEATURES_INDEX.md](./CORE_FEATURES_INDEX.md) - Core Vision features
- [GRIDD.md](../daemons/enhanced/GRIDD.md) - Grid Daemon
- [RECORDD.md](../daemons/enhanced/RECORDD.md) - Recording Daemon
- [STEREOD.md](../daemons/enhanced/STEREOD.md) - Stereo Pipeline
- [ADDITIONAL_STEREO_FEATURES.md](./ADDITIONAL_STEREO_FEATURES.md) - Possible Features Analysis
