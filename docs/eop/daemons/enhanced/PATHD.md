# Design Document: PATHD (Policy & Fusion Daemon)

> **Note:** PathD is a **daemon** (background process). It runs as a separate process with its own event loop, consuming perception data and publishing trajectories. See [NAMING_CONVENTIONS.md](../../NAMING_CONVENTIONS.md) for details.

## 1. Objective
PATHD is the primary ADAS policy and spatial fusion daemon. It consumes processed vision data from GridD and ModelV2 to generate a safe, collision-free trajectory for the vehicle.

## 2. Technical Architecture

### 2.1 Component Breakdown
1.  **Tracking (`track.py`):** Clusters BEV (Bird's Eye View) occupancy blobs into stable, ID-persistent objects.
2.  **Prediction (`predict.py`):** Uses a constant-velocity model to project object trajectories 3 seconds into the future.
3.  **Lateral Offset (`lateral_offset.py`):** Implements the Smart Offset Controller (SOC) logic to "bend" the trajectory away from threats.
4.  **Collision Avoidance:** Evaluates TTC (Time-To-Collision) against the predicted ego path.
5.  **ELAT (`elat.py`):** Enhanced Lateral Controller - stereo-based lateral obstacle avoidance and road boundary awareness.
6.  **ELON (`elon.py`):** Enhanced Longitudinal Controller - surface-aware speed adjustment and 3D lead tracking.

### 2.2 Trajectory Enhancement Pipeline
```
┌─────────────────────────────────────────────────────────────────┐
│                    PATHD TRAJECTORY PIPELINE                    │
└─────────────────────────────────────────────────────────────────┘

Vision Model (modelV2.predictedPath)
    ↓
┌─────────────┐    ┌─────────────┐    ┌─────────────────────────┐
│   Tracking  │ →  │  Collision  │ →  │   ELAT Module (stereo)  │
│  & Fusion   │    │  Avoidance  │    │  - Lateral obstacle     │
└─────────────┘    └─────────────┘    │    avoidance            │
                                      │  - Road boundary        │
                                      └───────────┬─────────────┘
                                                  ↓
┌─────────────────────────────────────────────────────────────────┐
│                  ELON Module (stereo)                           │
│                   - Surface speed adjust                        │
│                   - 3D lead tracking                            │
└───────────────────────────────┬─────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────────┐
│                 enhancedTrajectory (20Hz)                       │
│     (smooth, safe, surface-aware, obstacle-aware path)          │
└─────────────────────────────────────────────────────────────────┘
```

### 2.3 ELAT/ELON Integration

**ELAT (Enhanced Lateral Controller)** is a module within PathD that:
- Consumes stereo depth data from GRIDD (0-50m range)
- Performs lateral obstacle avoidance (steer around objects)
- Uses stereo road edges for lateral boundary constraints
- Refines lane position using 3D lane boundaries

**ELON (Enhanced Longitudinal Controller)** is a module within PathD that:
- Analyzes road surface quality (roughness, bumps)
- Adjusts speed for surface comfort
- Tracks lead vehicles in 3D for accurate distance/speed
- Compensates for hill gradients using stereo-derived slope

**Input:**
- `stereoGround` from GRIDD (ground plane + depth + boundaries)
- `gridObjects` (3D obstacle positions)

**Output:**
- ELAT: Lateral trajectory adjustments (y-offsets)
- ELON: Speed adjustments, vertical trajectory (z-offsets)
- Surface quality score (0.0-1.0)

See [ENHANCED_FEATURES_INDEX.md](../ENHANCED_FEATURES_INDEX.md) for ELAT/ELON details.

## 3. File, Class & Parameter Management
*   **Module:** `selfdrive/pathd/pathd.py`
*   **Class:** `PathD`
*   **Parameters:**
    *   `EOPTrackEnabled`: Enables BEV blob tracking.
    *   `EOPPredictEnabled`: Enables trajectory prediction.

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Cluster Tracking | ✅ Done | `track.py` (BEV cluster tracker). |
| Trajectory Prediction | ✅ Done | `predict.py` (constant-velocity horizon). |
| Lateral Offset (SOC) | ✅ Done | `lateral_offset.py` (trajectory-bending). |
| Collision Avoidance | ✅ Done | TTC-based emergency braking. |
| Enhanced Trajectory | ✅ Done | 20Hz publishing (`enhancedTrajectory`). |
| Lane Integrity | ✅ Done | Multi-layer boundary safety stack. |
| Confidence Fallback | ✅ Done | Graceful model-only fallback. |
