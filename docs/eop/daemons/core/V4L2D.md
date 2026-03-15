# Design Document: V4L2D (Camera Service)

## 1. Objective
V4L2D is the unified camera capture service for EOP. It replaces the legacy `camerad` by providing a dynamic, sensor-aware capture pipeline optimized for the RK3588 ISP.

## 2. Technical Architecture

### 2.1 Dynamic Discovery
To handle non-deterministic device node numbering, V4L2D implements **Dynamic Sensor-Aware Discovery**:
*   **Method:** Scans `/sys/class/video4linux/video*/name`.
*   **Matching:** Matches sensor strings (e.g., `ox03c10`, `gc4653`) combined with driver path hints (`mainpath`, `mp`).
*   **Result:** Automatically maps physical CSI ports to openpilot stream types (`STREAM_ROAD`, `STREAM_STEREO_LEFT`, etc.).

### 2.2 V4L2 MPLANE & DMA-BUF
*   **MPLANE:** Utilizes the Multi-Plane API required by Rockchip ISP drivers for NV12/RAW10 capture.
*   **Zero-Copy:** Implements system-heap **DMA-BUF** allocation. Frames are passed to VisionIPC via file descriptors, eliminating CPU copies for high-bandwidth 2K streams.

### 2.3 Feature Integration
*   **Stereo Gating:** Respects `EOPStereoEnabled` to skip initialization of secondary sensors, saving NPU/CPU resources.
*   **AE Sync:** Integrates with the `ExposureController` to provide software-level auto-exposure for sensors with limited internal AEC.

## 3. File & Class Management
*   **Daemon:** `system/v4l2d/v4l2d.py`
*   **Class:** `V4L2D`
*   **Driver:** `common/hardware/rk3588/camera/v4l2.py` (`V4L2Camera`)

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Dynamic Discovery | ✅ Done | Sensor-aware discovery implemented. |
| MPLANE Support | ✅ Done | Required for RK3588 ISP. |
| DMA-BUF Zero-Copy | ✅ Done | Using system heaps for efficiency. |
| AE Sync | ✅ Done | Via ExposureController integration. |
| Hot-Restart | ✅ Done | Per-camera thread recovery. |
| 500ms Watchdog | ⚠️ Partial | Timeout currently set to 1000ms in `v4l2.py`. |
| Resource Affinity | ❌ Pending | `sched_setaffinity` not yet in daemon. |
