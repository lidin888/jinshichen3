# `selfdrive/gridd`

GridD — perception daemon (vision layer) for EnhancedOpenPilot.

## Overview

GridD consumes stereo camera frames from VisionIPC (published by `v4l2d`), computes depth and segmentation, and produces a BEV (Bird's Eye View) occupancy grid for path planning.

## Architecture

```
v4l2d (all cameras)
    │
    ├─ road/wide_road ──► modeld (Core 0 - Vision)
    │
    └─ stereo_left/right ──► gridd
                              │
                              ├─ depth_map.py  → SGBM stereo XYZ (CPU)
                              ├─ scene_seg.py  → foreground mask (NPU Core 1)
                              ├─ pp_liteseg.py → road mask (NPU Core 1)
                              │
                              └─ YOLO (NPU Core 2) ──► object types
                                    ↑
                                    └─ Sent to gridd for fusion
                                        │
                                        ▼
                                  lazy_bev.py → BEV occupancy grid
                                        │
                                        ▼
                                  gridObjects ──► pathd
```

## NPU Allocation

| Core | Models | TOPS | Priority |
|------|--------|------|----------|
| **Core 0** | driving_vision | 2.0 | CRITICAL - Exclusive |
| **Core 1** | SceneSeg + PP-LiteSeg | 1.5 | Stereo segmentation |
| **Core 2** | policy + YOLO + traffic | 1.05 | Policy priority scheduling |

**Total: 4.55 / 6.0 TOPS (76% utilized)**

### Core 1 - Stereo Segmentation Pipeline
Both run on stereo camera frames:
- **SceneSeg**: Binary foreground mask (1.0 TOPS @ 512×288)
- **PP-LiteSeg**: Road segmentation (0.5 TOPS @ 320×320)

### Core 2 - Policy & Dual YOLO Pipeline
Scheduled with strict priority:
1. **Policy model** (0.5 TOPS) - 20Hz, CRITICAL, runs first
2. **YOLO-nano (road)** (0.4 TOPS) - 20Hz, object classification
3. **YOLO-nano (stereo_right)** (0.4 TOPS) - 20Hz, object classification

**Note**: YOLO runs on Core 2 (not Core 1) for better load balancing. SceneSeg mask is fused with YOLO detections via `yolo_objdet.YoloSceneSegFusion`.

## Modules

| Module | Purpose | NPU Core | Input Source | Output |
|--------|---------|----------|--------------|--------|
| `gridd.py` | Main daemon orchestration | - | v4l2d VisionIPC | `gridObjects` message |
| `depth_map.py` | SGBM stereo matching | CPU | stereo_left/right | XYZ point cloud |
| `scene_seg.py` | Foreground segmentation | **Core 1** | stereo_left (rectified) | Binary mask |
| `pp_liteseg.py` | Road segmentation | **Core 1** | stereo_left (rectified) | Road mask |
| `yolo_objdet.py` | Object classification | **Core 2** | stereo_left (resized) | Typed detections |
| `lazy_bev.py` | BEV grid fusion | CPU | XYZ + masks + detections | Occupancy grid |

## Object Type Classification

### SceneSeg (Core 1)
- **Output**: Binary mask (1 = obstacle, 0 = free)
- **Rate**: 20Hz
- **Purpose**: Detect any foreground object

### YOLO-nano (Core 2)
- **Output**: Object types (car, truck, bike, person, bus)
- **Rate**: 20Hz
- **Input**: 320×320 resized from full frame
- **Fusion**: YOLO bboxes + SceneSeg mask → typed grid cells

## Input from v4l2d

- **VisionIPC streams** (from `v4l2d`, server name "stereod"):
  - `VISION_STREAM_STEREO_LEFT` (4) - Left camera NV12 frames
  - `VISION_STREAM_STEREO_RIGHT` (5) - Right camera NV12 frames

## Output

- **`gridObjects`** (20 Hz): BEV occupancy grid with:
  - Resolution and dimensions
  - Occupancy probability layer
  - **Object type layer** (from YOLO on Core 2)
  - Grid origin and yaw
  - Source flags

## Configuration

```python
# SGBM parameters (in depth_map.py)
DOWNSCALE = 4  # 4x downscale for 20Hz performance
NUM_DISPARITIES = 160
BLOCK_SIZE = 5

# BEV grid parameters (from lazy_bev.py)
RESOLUTION_M = 0.5  # 0.5m per cell
GRID_WIDTH = 40     # 20m lateral (±10m)
GRID_HEIGHT = 200   # 100m forward
DECAY_TIME_S = 0.5  # 500ms occupancy decay

# YOLO parameters (from yolo_objdet.py)
YOLO_INPUT_SIZE = (320, 320)  # Fast for Core 2
YOLO_CLASSES = ["person", "bicycle", "car", "motorcycle", "bus", "truck"]
YOLO_CORE = "2"  # Runs on Core 2 (not Core 1!)
YOLO_FREQUENCY = 20  # Hz (same as policy)

# PP-LiteSeg parameters (from pp_liteseg.py)
PPLITESEG_INPUT_SIZE = (320, 320)  # Reduced for Core 1 fit
PPLITESEG_CORE = "1"  # Runs on Core 1 with SceneSeg
```

## Implementation Steps

### Step 1: YOLO on Core 2 ✅
- `yolo_objdet.py` configured for Core 2 (`use_npu_cores="2"`)
- Lower priority than policy (runs after policy each frame)
- Sends detections to gridd for fusion

### Step 2: Core 1 Segmentation ✅
- SceneSeg (1.0 TOPS) + PP-LiteSeg (0.5 TOPS) = 1.5 TOPS
- Both process same stereo frame
- Output masks fused in lazy_bev

### Step 3: Core 2 Scheduling
```python
# In modeld/policy runner:
# 1. Policy inference FIRST (guaranteed 20Hz)
# 2. YOLO inference SECOND (20Hz, ~8ms)
# 3. Traffic light THIRD (10Hz, every 2nd frame, ~3ms)
```

## Performance

Target: 20 Hz on RK3588 A76 big cores + NPU

| Component | Time | Core |
|-----------|------|------|
| SGBM depth | ~15ms | CPU (A76) |
| SceneSeg | ~20ms | NPU Core 1 |
| PP-LiteSeg @ 320×320 | ~12ms | NPU Core 1 |
| Policy | ~5ms | NPU Core 2 |
| YOLO-nano @ 320×320 | ~8ms | NPU Core 2 |
| BEV update | ~5ms | CPU |

**Total latency**: ~50ms per frame (meets 20Hz budget)

**NPU Core 1**: ~32ms parallel (SceneSeg + PP-LiteSeg)  
**NPU Core 2**: ~13-16ms sequential (Policy → YOLO → [Traffic])

## Safety Notes

1. **Policy has priority** on Core 2 - runs first every frame
2. **YOLO is best-effort** - runs after policy, 20Hz if time permits
3. **SceneSeg is critical** - provides obstacle detection on Core 1
4. **PP-LiteSeg is supplementary** - road segmentation, can degrade gracefully

## See Also

- `system/v4l2d/` - Publishes stereo frames
- `selfdrive/pathd/` - Consumes grid, path planning
- `selfdrive/modeld/` - Policy model on Core 2
- `selfdrive/modeld/vision/yolo_rknn.py` - YOLO RKNN wrapper
