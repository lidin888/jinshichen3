# RK3576 Premium Hardware Abstraction

Complete hardware abstraction layer for RK3576 Premium platform with 5-camera support.

## Overview

RK3576 is the **premium tier** platform for EOP with extended capabilities:

| Feature | RK3588 (Base) | RK3576 (Premium) |
|---------|---------------|------------------|
| Cameras | 4× (OX03C10 + GC4653) | **5×** (OX03C10 + GC4653) |
| Wide Camera | 8mm | **1.7mm, 150° FOV** |
| Stereo | 3.6mm lenses, 80mm baseline | **3.6mm lenses, 160mm baseline** |
| Telephoto | ❌ No | ✅ **16mm, 20° FOV** (150-300m range) |
| Display | 7" 1024×600 | **9.3" 1600×600** (ultrawide) |
| Stereo Baseline | 80mm | **160mm** (2× depth accuracy) |
| NPU | 6 TOPS (3 cores) | 6 TOPS (3 cores) (same) |
| Dual Model | ❌ No | ✅ **Standard + Long-range** |

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    RK3576 PREMIUM PLATFORM                      │
└─────────────────────────────────────────────────────────────────┘
                              │
    ┌─────────────────────────┼─────────────────────────┐
    │                         │                         │
┌───▼──────────┐  ┌──────────▼──────────┐  ┌──────────▼──────────┐
│   5-CAMERA   │  │       NPU           │  │     DUAL DISPLAY    │
│    ARRAY     │  │   (6 TOPS, 3core)   │  │   (9.3" + HDMI)     │
├──────────────┤  ├─────────────────────┤  ├─────────────────────┤
│ Road (8mm)   │  │ Core 0: Driving+    │  │ DSI: 1600×600       │
│ Wide (8mm)   │  │        Long-range   │  │ Touch: Capacitive   │
│ Stereo Left  │  │ Core 1: SceneSeg    │  │ HDMI: 1920×1080     │
│ Stereo Right │  │ Core 2: YOLO+Policy │  │                     │
│ Tele (16mm)  │  │                     │  │                     │
└──────────────┘  └─────────────────────┘  └─────────────────────┘
```

## File Structure

```
common/hardware/rk3576/
├── __init__.py           # Module exports
├── README.md             # This file
├── config.py             # Platform configuration
├── hardware.py           # Main hardware controller
├── pins.py               # GPIO pin definitions
├── gpio.py               # GPIO controller
├── npu.py                # NPU manager (3-core)
├── camera/
│   ├── __init__.py
│   ├── hal.py            # Camera HAL (5-camera)
│   ├── csi.py            # MIPI-CSI2 interface
│   └── sensors/
│       ├── __init__.py
│       └── ox03c10.py    # OX03C10 sensor driver
```

## 5-Camera Array

| ID | Camera | Sensor | Lens | FOV | Purpose | NPU Core |
|----|--------|--------|------|-----|---------|----------|
| 0 | Road | OX03C10 | 8mm | 120° | Primary driving | Core 0 |
| 1 | Wide Road | OX03C10 | 1.7mm | 150° | Wide context | Core 0 |
| 2 | Stereo Left | **GC4653** | 3.6mm | 110° | Depth left | Core 1 |
| 3 | Stereo Right | **GC4653** | 3.6mm | 110° | Depth right | Core 1 |
| 4 | **Telephoto** | OX03C10 | **16mm** | **20°** | **Long-range** | Core 2 |

### Long-Range Benefits

```
Standard (RK3588, 0-150m):    Premium (RK3576, 0-300m):
┌─────────────────────┐       ┌───────────────────────────────────┐
│ [Lead] 80m          │       │ [Lead] 80m  [Lead] 250m          │
│                     │       │                                   │
│ [Curve] visible     │       │ [Curve] 150m  [Curve] 300m       │
│                     │       │                      [Traffic]    │
│ My Car              │       │ My Car                            │
└─────────────────────┘       └───────────────────────────────────┘
```

## Dual-Model Architecture

RK3576 runs **two driving models simultaneously**:

1. **Standard Model** (0-150m range)
   - Runs on road camera
   - Full feature detection

2. **Long-Range Model** (150-300m range)  
   - Runs on telephoto camera
   - Early lead detection
   - Distant curve prediction

### NPU Allocation

```python
# Core 0: 2.0 TOPS
- driving_vision (road camera)
- long_range_vision (telephoto)  # NEW

# Core 1: 1.5 TOPS  
- SceneSeg (stereo_left)
- PP-LiteSeg

# Core 2: 1.3 TOPS
- Policy network
- YOLO-road
- YOLO-stereo_right
```

## Usage Example

```python
from openpilot.common.hardware.rk3576 import RK3576Hardware

# Initialize hardware
hw = RK3576Hardware()
hw.initialize()

# Get platform info
info = hw.get_platform_info()
print(f"Platform: {info['platform']}")  # rk3576
print(f"Cameras: {info['cameras']}")   # 5
print(f"Telephoto: {info['telephoto_enabled']}")  # True

# Start all cameras
hw.camera.start_all_streams()

# Get thermal status
status = hw.get_performance_stats()
print(f"CPU: {status['cpu_temp_c']}°C")
print(f"NPU: {status['npu_temp_c']}°C")

# Adjust fan
hw.set_fan_speed(70)  # 70%

# Cleanup
hw.cleanup()
```

## Telephoto Camera Integration

```python
# Get telephoto frame
frame = hw.camera.get_frame('telephoto')

# Get long-range detections
# (Processed by long_range_vision model on NPU Core 0)
```

## Display Configuration

### Primary Display (9.3" DSI)
- Resolution: 1600×600
- Touch: Capacitive multi-touch
- Interface: 4-lane MIPI DSI

### Secondary Display (HDMI)
- Resolution: 1920×1080
- Purpose: Debug/mirror
- Hot-pluggable

## Stereo Depth

160mm baseline provides **2× better depth accuracy** than RK3588 (160mm vs 80mm):

```python
# Stereo configuration
baseline = hw.config.get_stereo_baseline_m()  # 0.16m (160mm)
max_depth = hw.config.STEREO_MAX_DEPTH_M      # 150m
```

## Reference SDK

Based on **RongPin RK3576 SDK**:
- Location: `third_party/rk3576_sdk/`
- Source: `/run/user/1000/gvfs/smb-share:.../RPDZKJ/rp-rk3576/`
- SDK: `rk3576-linux-SDK-20251227.tar.gz`

## See Also

- [RK3576_PLATFORM.md](../../../docs/eop/hardware/RK3576_PLATFORM.md) - Full platform design
- [RK3588 HAL](../rk3588/) - Base platform reference
- [EOP Overview](../../../docs/eop/OVERVIEW.md) - System architecture
