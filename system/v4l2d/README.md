# `system/v4l2d`

V4L2 Camera Daemon - All cameras (road, wide_road, stereo_left, stereo_right)

## Overview

v4l2d handles camera capture for **all cameras** using V4L2 (Video4Linux2) API:
- **Road camera** (OX03C10) - forward driving view
- **Wide road camera** (OX03C10) - wide-angle view  
- **Stereo left** (GC4653) - depth estimation
- **Stereo right** (GC4653) - depth estimation

It publishes frames via VisionIPC for consumption by:
- `modeld` - consumes road/wide_road
- `gridd` - consumes stereo_left/right (for depth_map and pp_liteseg)

## Architecture (Merged)

```
┌─────────────────────────────────────────────────────────────┐
│                    v4l2d (All Cameras)                       │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────┐    VisionIPC     ┌─────────────┐           │
│  │ road        │ ─────────────────►│   modeld    │           │
│  │ (OX03C10)   │                   │             │           │
│  └─────────────┘                   └─────────────┘           │
│                                                              │
│  ┌─────────────┐    VisionIPC     ┌─────────────┐           │
│  │ wide_road   │ ─────────────────►│             │           │
│  │ (OX03C10)   │                   │             │           │
│  └─────────────┘                   └─────────────┘           │
│                                                              │
│  ┌─────────────┐    VisionIPC     ┌─────────────────────┐   │
│  │ stereo_left │ ─────────────────►│       gridd         │   │
│  │ (GC4653)    │                   │  ┌───────────────┐  │   │
│  └─────────────┘                   │  │  depth_map.py │  │   │
│                                    │  │  (SGBM XYZ)   │  │   │
│  ┌─────────────┐    VisionIPC     │  └───────────────┘  │   │
│  │ stereo_right│ ─────────────────►│  ┌───────────────┐  │   │
│  │ (GC4653)    │                   │  │pp_liteseg.py  │  │   │
│  └─────────────┘                   │  │ (road mask)   │  │   │
│                                    │  └───────────────┘  │   │
│                                    │  ┌───────────────┐  │   │
│                                    │  │  lazy_bev.py  │  │   │
│                                    │  │ (occupancy)   │  │   │
│                                    │  └───────────────┘  │   │
│                                    └─────────────────────┘   │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Merge History

**Before (split):**
- `v4l2d` - road, wide_road
- `stereod` - stereo_left, stereo_right (separate daemon)

**After (merged):**
- `v4l2d` - ALL cameras (road, wide_road, stereo_left, stereo_right)

**Why merged:**
- Both used V4L2 for capture
- Both published to VisionIPC
- Both at 20Hz
- Code duplication in camera management
- stereod became capture-only after processing moved to gridd

## Output

- **VisionIPC Streams**:
  - `VISION_STREAM_ROAD` - Road camera NV12
  - `VISION_STREAM_WIDE_ROAD` - Wide road camera NV12
  - `VISION_STREAM_STEREO_LEFT` (4) - Left stereo NV12
  - `VISION_STREAM_STEREO_RIGHT` (5) - Right stereo NV12

- **cereal messaging**:
  - `roadCameraState` - Road camera metadata
  - `wideRoadCameraState` - Wide camera metadata
  - `stereoCameraState` - Left stereo metadata
  - `stereoCameraStateRight` - Right stereo metadata
  - `stereoObjects` - Empty (backward compat)

## Camera Configuration

v4l2d uses **dynamic sensor-aware discovery** to handle non-deterministic `/dev/videoN` numbering on RK3588. It scans sysfs for nodes matching specific sensor strings:

| Camera | Sensor | Default Node(s) | Discovery String |
|--------|--------|-----------------|------------------|
| Road | OX03C10 | `/dev/video0` | `ox03c10` + `mainpath` |
| Wide | OX03C10 | `/dev/video1` | `ox03c10` + `mainpath` |
| Stereo Left | GC4653 | `/dev/video22` | `gc4653` + `mainpath` |
| Stereo Right | GC4653 | `/dev/video31` | `gc4653` + `mainpath` |

**Features:**
- **MPLANE Support:** Fully implements V4L2 Multi-Plane API for Rockchip ISP compatibility.
- **Zero-Copy DMA-BUF:** Uses system heaps for zero-copy frame passing to VisionIPC.
- **Unified HAL:** RK3588 and RK3588S2 are supported via the same driver stack.

## VisionIPC Server Names

- **"camerad"** - Publishes road, wide_road
- **"stereod"** - Publishes stereo_left, stereo_right (kept for compatibility with gridd)

## Consumers

| Consumer | Consumes | Purpose |
|----------|----------|---------|
| `modeld` | road, wide_road | Driving model inference |
| `gridd` | stereo_left, right | Depth + segmentation + BEV grid |
| `gridd.depth_map` | stereo_left, right | SGBM stereo XYZ |
| `gridd.pp_liteseg` | stereo_left (rectified) | Road segmentation |

## See Also

- `selfdrive/gridd/` - Consumes stereo frames, produces BEV grid
- `selfdrive/gridd/depth_map.py` - SGBM depth from stereo
- `selfdrive/gridd/pp_liteseg.py` - Road segmentation
- `common/hardware/rk3588/hardware.py` - Camera configuration
