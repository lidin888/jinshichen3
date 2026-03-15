# Design Document: LOGGERD (Data Logging Service)

## 1. Objective
LOGGERD is responsible for high-performance recording of all cereal messages and hardware-accelerated video streams. It ensures that every drive is documented for offline analysis, training, and debugging.

## 2. Technical Architecture

### 2.1 Video Encoding (RKMPP)
LOGGERD is optimized for the RK3588 hardware encoder:
*   **Codec:** H.265 (HEVC) via the `h265_rkmpp` GStreamer/FFmpeg backend.
*   **Streams:**
    *   `fcamera.hevc`: Road camera (8mm).
    *   `wcamera.hevc`: Wide road camera (1.7mm).
    *   `ecamera.hevc`: Stereo right (for depth validation).
*   **Zero-Copy:** Consumes frames directly from `V4L2D` via DMA-BUF, minimizing CPU utilization during 2K/4K encoding.

### 2.2 Message Logging
*   **Format:** Log segments are stored in the `.qlog` (lightweight) and `.rlog` (comprehensive) Cap'n Proto formats.
*   **Segmenting:** Logs are split every 60 seconds into a new folder with a consistent timestamp.

## 3. File & Class Management
*   **Logic:** `system/loggerd/loggerd.cc`
*   **Encoder:** `system/loggerd/encoder/v4l_encoder.cc`

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| RKMPP Encoding | ✅ Done | Using `h265_rkmpp` backend. |
| Quad-Camera Log | ✅ Done | Road, Wide, Stereo L/R support. |
| DMA-BUF Zero-Copy | ✅ Done | Direct hardware frame passing. |
| Storage Guardian | ✅ Done | Automated log rotation (90% trigger). |
| 60s Segmenting | ✅ Done | Aligned with upstream standard. |
