# Design Document: RECORDD (DVR Ring-Buffer)

> **Note:** RecordD is a **daemon** (background process). It runs as a separate process with its own event loop, managing continuous video recording. See [NAMING_CONVENTIONS.md](../../NAMING_CONVENTIONS.md) for details.

## 1. Objective
RecordD provides continuous high-resolution recording of the vehicle's environment using the RK3588's hardware encoder. It serves as a digital video recorder (DVR) for event documentation and ADAS debugging.

## 2. Technical Architecture

### 2.1 Video Pipeline
*   **Source:** VisionIPC stream `STREAM_STEREO_RIGHT` (published by `v4l2d`).
*   **Resolution:** 2560×1440 (2K).
*   **Encoder:** `MPPEncoder` (Rockchip Hardware MPP).
    *   **Codec:** H.265 (HEVC).
    *   **Bitrate:** 8 Mbps (Configurable).

### 2.2 Storage Strategy (Ring-Buffer)
RecordD implements a managed ring-buffer to prevent SD card overflow:
*   **Segment Duration:** 60 seconds per file.
*   **Total Capacity:** Configurable via `EOPRecordDurationMin` (Default: 5 minutes).
*   **Pruning:** Deletes the oldest segment when the total duration or disk limit is reached.
*   **Mount Point:** `/media/sd/dvr/` (SD Card) or `/data/media/dvr/` (Internal).

### 2.3 Event Snapshots
*   **Manual Snap:** Triggered via `EOPRecordSnap` (UI button).
*   **Crash Snap:** Triggered by `LSM6DS3` hardware interrupt.
*   **Action:** Copies the current ring-buffer segments to a persistent `/data/media/snap/` folder with a unique timestamp.

## 3. File, Class & Parameter Management
*   **Module:** `selfdrive/recordd/recordd.py`
*   **Class:** `RecordD`
*   **Parameters:**
    *   `EOPRecordEnabled`: Master toggle.
    *   `EOPRecordDurationMin`: Ring-buffer depth.
    *   `EOPRecordSnapOnCrash`: Auto-save on IMU event.

## 5. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| RKMPP Encoding | ✅ Done | Using `h265_rkmpp` via `MPPEncoder`. |
| 2K Resolution | ✅ Done | 2560x1440 stereo_right stream. |
| Ring-Buffer | ✅ Done | 60s segments with pruning. |
| Manual Snap | ✅ Done | `EOPRecordSnap` parameter support. |
| Crash Snap | 🏗️ In Progress | IMU-interrupt trigger pending in `sensord`. |
| Disk Guardian | ✅ Done | Free space monitoring (1GB limit). |
