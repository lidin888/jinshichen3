# Design Document: GRIDD (Vision Perception Layer)

> **Note:** GridD is a **daemon** (background process). It runs as a separate process with its own event loop, consuming camera frames and publishing perception data. See [NAMING_CONVENTIONS.md](../../NAMING_CONVENTIONS.md) for details.

## 1. Objective
GridD is the primary vision perception daemon for EOP. it transforms raw stereo camera frames into high-level spatial data, including depth maps, semantic masks, and occupancy grids.

## 2. Technical Architecture

### 2.1 Perception Pipeline
GridD processes the `stereo_left` and `stereo_right` streams:
1.  **Stereo Depth:** Uses SGBM (Semi-Global Block Matching) on the A76 big cores to generate a 3D point cloud.
2.  **Scene Segmentation:** Runs `SceneSeg` (NPU Core 1) to identify drivable area and objects.
3.  **Road Edge Detection:** Runs `PP-LiteSeg` (NPU Core 1) to identify physical road boundaries.
4.  **Object Classification:** Runs dual `YOLO-nano` models (NPU Core 2) for multi-camera object typing.

### 2.2 Spatial Mapping (BEV)
Outputs are fused into a **Bird's Eye View (BEV) Occupancy Grid**:
*   **Resolution:** 0.2m per cell.
*   **Range:** 50m forward, 10m lateral.
*   **Output Service:** `gridObjects` (20Hz).

## 3. File, Class & Parameter Management
*   **Module:** `selfdrive/gridd/gridd.py`
*   **Class:** `GridD`
*   **Parameters:**
    *   `EOPGridEnabled`: Master toggle for the perception layer.
    *   `EOPStereoEnabled`: Required for depth map generation.

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Stereo Depth (SGBM) | ✅ Done | CPU A76 implementation. |
| Scene Segmentation | ✅ Done | NPU Core 1 (`SceneSegLite`). |
| Road Edge (PP-Lite) | ✅ Done | NPU Core 1. |
| Dual YOLO | ✅ Done | NPU Core 2. |
| BEV Occupancy Grid | ✅ Done | 20Hz publishing (`gridObjects`). |
| NPU Throttling | 🏗️ In Progress | Thermal monitoring not yet active. |
| Staleness Check | ⚠️ Partial | Basic `recv` timeout; frame-sync check pending. |
