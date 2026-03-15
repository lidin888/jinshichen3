# Removal Document: CAMERAD (Legacy)

## 1. Rationale for Removal
The original `camerad` was heavily optimized for Qualcomm Spectra ISP hardware and specialized monocular camera stacks. It was not designed for the multi-lane, multi-plane V4L2 architecture of the RK3588.

## 2. Superseded By
*   **Replacement:** **V4L2D** (`system/v4l2d/`)
*   **Advantage:** Implements dynamic sensor-aware discovery and zero-copy DMA-BUF passing. Consolidates both road/wide and stereo capture into a single unified daemon.

## 4. Tracking Status

| Action | Status | Note |
|--------|--------|------|
| Camerad Removal | ✅ Done | Legacy binary and most of its logic removed. |
| V4L2D Replacement | ✅ Done | Unified V4L2 MPLANE daemon active. |
| Daemon Aliasing | ✅ Done | `process_config.py` maps `v4l2d` to `camerad`. |
