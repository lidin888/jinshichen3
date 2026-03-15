# Design Document: MODELD (NPU Inference Service)

## 1. Objective
ModelD is the performance-critical engine for running neural network models. On the RK3588 platform, it is optimized to utilize the 3-core NPU (6 TOPS) efficiently while providing an optional path for high-performance PCIe accelerators.

## 2. Technical Architecture

### 2.1 RKNN Runtime
*   **Engine:** RKNN-Toolkit2 Lite.
*   **NPU Allocation:**
    *   **Core 0:** Reserved for the primary vision model (`driving_vision`).
    *   **Core 1:** Shared between SceneSeg and PP-LiteSeg.
    *   **Core 2:** Shared between Policy and dual YOLO-nano object detectors.

### 2.2 Inference Pipeline
*   **Zero-Copy:** Directly consumes DMA-BUF file descriptors from `V4L2D` via VisionIPC, avoiding CPU-side pre-processing where possible.
*   **Scheduling:** Uses a strict priority-based queue to ensure the Driving Policy model always completes within its 50ms frame budget.

### 2.3 Hardware Versatility
ModelD supports a tiered hardware approach:
1.  **On-chip NPU:** Default 6 TOPS configuration.
2.  **AX650N PCIe:** Auto-detected (72 TOPS). Offloads all segmentation and object detection to the external card.
3.  **Hailo-8 PCIe:** Supported for specialized vision tasks.

## 3. File & Class Management
*   **Runner:** `selfdrive/modeld/runners/rknn_runner.py`
*   **Models:** `selfdrive/modeld/vision/` (RKNN-quantized `.rknn` models).

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| RKNN Runtime | ✅ Done | `RKNNRunner` using RKNN-Toolkit2 Lite. |
| Core Allocation | ✅ Done | Masking for Cores 0, 1, 2 implemented. |
| Zero-Copy | ✅ Done | VisionIPC DMA-BUF buffer passing. |
| AX650N Support | ❌ Pending | Auto-detection and offloading not yet active. |
| Hailo-8 Support | ❌ Pending | Driver integration in progress. |
| Thermal Throttling | 🏗️ In Progress | Basic frame-rate reduction logic pending. |
| Output Validation | ✅ Done | Model-sanity checks in `modeld` loop. |
