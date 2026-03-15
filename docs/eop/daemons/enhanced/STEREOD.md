# Design Document: STEREOD (Stereo Vision Pipeline)

> **Note:** StereoD is not a single daemon but a **pipeline** comprising multiple components: `v4l2d` (capture daemon), `gridd` (perception daemon), and `pathd` (policy daemon). This document describes the overall stereo vision system. See [NAMING_CONVENTIONS.md](../../NAMING_CONVENTIONS.md) for details.

## 1. Objective
The Stereo Vision Pipeline provides high-fidelity depth perception, 3D object detection, and physical boundary identification (RED) using the RK3588's dual CSI-DPHY interfaces.

## 2. Technical Architecture

### 2.1 Hardware Requirements
*   **Sensors:** 2× GC4653 2K sensors.
*   **Sync:** Hardware-level frame synchronization (Master/Slave).
*   **Interface:** RKISP1 Multi-Plane (MPLANE).

### 2.2 Feature Gating
The pipeline is a first-class EOP feature and can be dynamically enabled/disabled.
*   **Parameter:** `EOPStereoEnabled` (bool)
*   **Logic:** 
    *   If `False`: `v4l2d` does not initialize the `stereo_left` and `stereo_right` camera sessions.
    *   If `False`: `gridd` (GridD) exits or remains in a low-power idle state.

### 2.3 Component Breakdown
1.  **Capture (`v4l2d`):** Handles raw frame acquisition and publishes to VisionIPC.
2.  **Depth Map (`gridd.depth_map`):** SGBM (Semi-Global Block Matching) on the A76 big cores.
3.  **Perception (`gridd.scene_seg`):** NPU-accelerated SceneSeg and PP-LiteSeg for drivable area and road edges.
4.  **Spatial Fusion (`pathd`):** Consumes occupancy grids to provide safety offsets.

## 4. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| GC4653 Sensors | ✅ Done | 2K stereo pair implemented. |
| Master/Slave Sync | ✅ Done | DPHY hardware-level sync. |
| V4L2 MPLANE | ✅ Done | Unified RK3588 HAL. |
| Dynamic Gating | ✅ Done | `EOPStereoEnabled` parameter support. |
| SGBM Depth Map | ✅ Done | CPU-accelerated (A76) implementation. |
| NPU Segmentation | ✅ Done | SceneSeg/PP-LiteSeg on NPU Core 1. |
