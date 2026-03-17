# Design Document: RK3576 Premium Platform (5-Camera + Ultrawide Display)

> **Platform:** Rockchip RK3576  
> **NPU:** 6 TOPS (same as RK3588)  
> **Display:** 9.3-inch DSI 1600x600 (ultrawide)  
> **Cameras:** 5× (OX03C10 + GC4653) - 1.7mm wide / 8mm road / GC4653 stereo / 16mm tele  
> **Use Case:** Full-featured ADAS with long-range highway enhancement  

---

## 1. Platform Overview

### 1.1 RK3576 vs RK3588 Comparison

| Feature | RK3588 (Current) | RK3576 (Target) | Impact |
|---------|------------------|-----------------|--------|
| **CPU** | 4×A76 + 4×A55 | 4×A76 + 4×A55 | Same compute |
| **NPU** | 3 cores × 2 TOPS = 6 TOPS | 6 TOPS | **Same AI performance** |
| **GPU** | Mali-G610 MC4 | Mali-G52 MC3 | Similar graphics |
| **ISP** | Triple 8K@30fps | Quad 5K@30fps | **More camera channels** |
| **Video Decode** | 8K@60fps | 8K@60fps | Same |
| **Video Encode** | 8K@30fps | 8K@30fps | Same |
| **DSI Output** | 2×4-lane DSI | 1×4-lane DSI | Single display |
| **CSI Input** | 4×4-lane MIPI | 5×4-lane MIPI | **+1 camera** |
| **PCIe** | 4 lanes | 4 lanes | Same expansion |
| **Process** | 8nm | 8nm | Same efficiency |

### 1.2 Key Improvements

```
┌─────────────────────────────────────────────────────────────────┐
│                    RK3576 IMPROVEMENTS                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ✅  5th Camera Channel (narrow telephoto)                      │
│     → Standard: 8mm road, 1.7mm wide, 3.6mm stereo pair        │
│     → NEW: 16mm FOV (telephoto for long-range detection)       │
│                                                                  │
│  ✅  9.3-inch Ultrawide Display (1600×600)                      │
│     → 8:3 aspect ratio for enhanced UI layout                  │
│     → Side panels for navigation/settings                      │
│                                                                  │
│  ✅  6 TOPS NPU (unchanged)                                     │
│     → Same model performance as RK3588                         │
│     → All EOP features supported                               │
│                                                                  │
│  ⚠️  Single DSI (vs dual on RK3588)                            │
│     → Choose: 9.3-inch OR 7-inch, not both                     │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 2. 5-Camera Architecture

### 2.1 Camera Layout

```
┌─────────────────────────────────────────────────────────────────┐
│                    5-CAMERA SETUP (RK3576)                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    WINDSHIELD                            │   │
│  │                                                          │   │
│  │    [Wide Road]        [Road]        [Narrow/Tele]       │   │
│  │     1.7mm lens       8mm lens        16mm lens          │   │
│  │     110° HFOV        110° HFOV        35° HFOV          │   │
│  │     0-150m           0-150m           30-300m           │   │
│  │     ┌─────┐          ┌─────┐          ┌─────┐           │   │
│  │     │ CSI1│          │ CSI0│          │ CSI4│           │   │
│  │     └─────┘          └─────┘          └─────┘           │   │
│  │                                                          │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                   │
│  BUMPER (Stereo Pair - 160mm Baseline)                         │
│  ┌───────────────────────────┬───────────────────────────┐     │
│  │                           │                           │     │
│  │  [Stereo Left]            │            [Stereo Right] │     │
│  │   3.6mm lens              │             3.6mm lens    │     │
│  │   ┌─────┐                 │             ┌─────┐       │     │
│  │   │ CSI2│◄──── 160mm ────►│             │ CSI3│       │     │
│  │   └─────┘    baseline     │             └─────┘       │     │
│  │                           │                           │     │
│  └───────────────────────────┴───────────────────────────┘     │
│                                                                  │
│  Camera Allocation:                                              │
│  - CSI0: Road (primary)              → modeld                   │
│  - CSI1: Wide Road                   → modeld                   │
│  - CSI2: Stereo Left                 → gridd (depth)            │
│  - CSI3: Stereo Right                → gridd (seg + YOLO)       │
│  - CSI4: Telephoto/Narrow (NEW)      → longrange_modeld         │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 Camera Specifications

| Camera | Sensor | Lens | HFOV | Baseline | Purpose | Range |
|--------|--------|------|------|----------|---------|-------|
| **Road** | OX03C10 | **8mm** | ~39° | - | Primary driving | 0-150m |
| **Wide Road** | OX03C10 | **1.7mm** | **~150°** | - | Peripheral vision | 0-150m |
| **Stereo Left** | **GC4653** | **3.6mm** | **~110°** | **160mm** | Depth estimation | 0-160m |
| **Stereo Right** | **GC4653** | **3.6mm** | **~110°** | **160mm** | Segmentation | 0-100m |
| **Telephoto** | OX03C10 | **16mm** | **~20°** | - | **Mid-to-long range** | **30-300m** |

### 2.3 16mm Telephoto Camera Details

```
┌─────────────────────────────────────────────────────────────────┐
│              TELEPHOTO CAMERA (16mm Lens)                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  FOV Comparison:                                                 │
│                                                                  │
│  Standard 8mm (~39° HFOV):          16mm (~20° HFOV):            │
│  ┌─────────────────────────┐        ┌─────────────┐             │
│  │\\         |         //│        │      |      │             │
│  │  \\       |       //  │        │      |      │             │
│  │    \\     |     //    │        │   A  |  B   │             │
│  │      \\   |   //      │        │      |      │             │
│  │        \\ | //        │        │      |      │             │
│  │          [C]          │        └──────[C]─────┘             │
│  │         //|\\         │                                    │
│  │       //  |  \\       │        A = Lane center             │
│  │     //    |    \\     │        B = Lead vehicle (far)      │
│  │   //      |      \\   │        C = Camera                  │
│  └─────────────────────────┘                                    │
│                                                                  │
│  Specifications:                                                 │
│  - Resolution: 1920×1080 (crop from 3MP)                        │
│  - Focus: Infinity-optimized (50m to horizon)                   │
│  - Use cases:                                                   │
│    • Highway lead detection at 150-300m                         │
│    • Early curve detection (1km+)                               │
│    • Traffic jam preview (over hills)                           │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 2.4 Stereo Baseline Comparison

| Platform | Display | Stereo Baseline | Effective Range | Use Case |
|----------|---------|-----------------|-----------------|----------|
| **RK3588** (7-inch) | 1024×600 | **80mm** | 0-50m | Urban/suburban |
| **RK3576** (9.3-inch) | 1600×600 | **160mm** | 0-160m | Highway/long-range |

**Why 160mm baseline for 9.3-inch?**

```
Stereo Depth Accuracy:
┌─────────────────────────────────────────────────────────────┐
│ Baseline vs Depth Error (3.6mm lens, 1920×1080, 1px disparity)│
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  80mm baseline (RK3588 7-inch):                             │
│  ├─ @ 10m: ±0.1m error (good)                               │
│  ├─ @ 30m: ±0.9m error (acceptable)                         │
│  └─ @ 50m: ±2.5m error (marginal)                           │
│                                                               │
│  160mm baseline (RK3576 9.3-inch):                          │
│  ├─ @ 10m: ±0.05m error (excellent)                         │
│  ├─ @ 30m: ±0.45m error (good)                              │
│  ├─ @ 50m: ±1.25m error (acceptable)                        │
│  └─ @ 100m: ±5m error (usable for large objects)            │
│                                                               │
│  Formula: depth = (focal × baseline) / disparity            │
│  → 2× baseline = 2× max accurate depth range                │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

**Mounting Considerations (160mm):**
- Wider bumper mounting points required
- Synchronized lens caps recommended (prevent dust differential)
- Calibration targets need larger pattern (1.5× size)
- Thermal expansion compensation more critical

---

## 3. Dual-Model Architecture

### 3.1 Two Driving Models

```
┌─────────────────────────────────────────────────────────────────┐
│              DUAL-MODEL VISION PIPELINE                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Model 1: Standard Driving Model                                 │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │ Input: road + wide_road (1920×1080 each)                  │  │
│  │ Output: path, lanes, leads (0-150m), road edges           │  │
│  │ NPU: 2.0 TOPS (NPU Core 0)                                │  │
│  │ Rate: 20 Hz                                               │  │
│  └───────────────────────────────────────────────────────────┘  │
│                              ↓                                   │
│                         controlsd                                │
│                              ↓                                   │
│  Model 2: Long-Range Model (NEW)                                 │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │ Input: telephoto 16mm (1920×1080)                         │  │
│  │ Output: leads (30-300m), curves (350m+), lane center      │  │
│  │ NPU: 1.0 TOPS (NPU Core 1)                                │  │
│  │ Rate: 10 Hz (sufficient for distant objects)              │  │
│  └───────────────────────────────────────────────────────────┘  │
│                              ↓                                   │
│                         longrange_modeld                         │
│                              ↓                                   │
│                         controlsd (fusion)                       │
│                                                                  │
│  NPU Allocation:                                                 │
│  - Core 0: Standard model (2.0 TOPS)                            │
│  - Core 1: Long-range model (1.0 TOPS) + SceneSeg (0.5 TOPS)   │
│  - Core 2: Stereo YOLO + Policy (1.3 TOPS)                      │
│  - Total: 4.8 TOPS (within 6 TOPS budget)                       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 Long-Range Model Outputs

```python
# cereal/log.capnp additions

struct LongRangeData @0x... {
  # Lead vehicles at distance
  leadsFar @0 :List(LeadData);
  # LeadData with extended range: 30m - 300m
  
  # Road curvature far ahead
  curvatureFar @1 :Float32;  # 1/m at 200-500m range
  curvatureConfidence @2 :Float32;
  
  # Lane center far ahead
  laneCenterFar @3 :List(Float32);  # x position at 100,200,300m
  
  # Traffic density estimate
  trafficDensityFar @4 :Float32;  # 0-1 based on distant vehicle count
  
  # Model timestamp
  modelExecutionTime @5 :Float32;
}
```

---

## 4. Enhanced Features with Telephoto

### 4.1 Enhanced VTSC (Vision Turn Speed Control)

| Mode | Standard Camera | + Telephoto | Benefit |
|------|-----------------|-------------|---------|
| **Detection Range** | 0-250m | 0-500m | See curves 2× earlier |
| **Comfort Decel** | 2.0 m/s² | 1.5 m/s² | Gentler slowing |
| **Highway Entries** | Late detection | Early preview | Better planning |
| **Mountain Roads** | Reactive | Predictive | Smoother handling |

### 4.2 Far Lead Detection

```python
# controlsd long-range lead fusion

def fuse_lead_detections(standard_leads, longrange_leads):
    """
    Combine close-range (standard) and far-range (telephoto) leads.
    """
    fused_leads = []
    
    # Standard model: 0-150m (high confidence)
    for lead in standard_leads:
        if lead.distance < 150:
            fused_leads.append(lead)
    
    # Long-range model: 150-300m (moderate confidence)
    for lead in longrange_leads:
        if 150 <= lead.distance < 400:
            # Adjust confidence based on distance
            lead.confidence *= (1 - (lead.distance - 150) / 250)
            fused_leads.append(lead)
    
    return fused_leads

# Result: Continuous lead tracking 0-300m
```

### 4.3 Traffic Preview

```
Standard View (0-150m):              Telephoto View (150-300m):
┌─────────────────────┐             ┌─────────────────────┐
│                     │             │                     │
│   [Lead] 80m        │             │   [Lead] 250m       │
│                     │             │   [Lead] 320m       │
│   [Curve visible]   │             │   [Curve start]     │
│                     │             │   [Traffic jam]     │
│   My Car            │             │                     │
│                     │             │                     │
└─────────────────────┘             └─────────────────────┘

Combined: Early warning of traffic 2km ahead on highways
```

---

## 5. UI for 9.3-inch + Dual Models

### 5.1 Layout

```
9.3-inch 1600x600 Layout (RK3576 Premium):

┌──────────────────────────────────────────────────────────────────┐
│[S] [Narrow Cam Active] [Speed] [VTSC Far: 500m] [ALCC] [Status] │ 60px
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────┐  ┌──────────────────────────────────┐  ┌────────┐ │
│  │ Settings │  │                                  │  │  Nav   │ │
│  │          │  │    Main Camera View              │  │        │ │
│  │ • ALCC   │  │    (Road 8mm 110°)               │  │ • Route│ │
│  │ • VTSC   │  │                                  │  │ • 2.5km│ │
│  │ • DLAT   │  │    Shows: path, lanes,           │  │ • Next │ │
│  │ • LCA    │  │    close leads, road edges       │  │ • Dist │ │
│  │ • SOC    │  │                                  │  │        │ │
│  └──────────┘  └──────────────────────────────────┘  └────────┘ │
│       280px              960px                           320px  │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  LONG-RANGE PREVIEW (Telephoto 16mm)                       │ │  120px
│  │  [Lead 200m] [Lead 280m] [Curve 350m] [Traffic detected]   │ │
│  └────────────────────────────────────────────────────────────┘ │
├──────────────────────────────────────────────────────────────────┤
│  [Controls]  [Drive Stats]  [System Status]  [Record]          │  60px
└──────────────────────────────────────────────────────────────────┘
```

### 5.2 Long-Range Indicator

```cpp
// Long-range preview bar at bottom
void drawLongRangePreview(LongRangeData lr_data) {
    // Horizontal bar showing distant objects
    float scale = 400.0f;  // Max range in meters
    
    // Background
    drawRect(0, 480, 1600, 120, COLOR_DARK_GRAY);
    
    // Distance markers
    for (int m = 100; m <= 400; m += 100) {
        int x = (int)((m / scale) * 1600);
        drawLine(x, 480, x, 600, COLOR_GRID);
        drawText(format("%dm", m), x - 20, 500, 20, COLOR_WHITE);
    }
    
    // Far leads
    for (auto& lead : lr_data.leadsFar) {
        int x = (int)((lead.distance / scale) * 1600);
        drawCircle(x, 540, 15, getColorForConfidence(lead.confidence));
        drawText(format("%.0fm", lead.distance), x - 25, 570, 18, COLOR_WHITE);
    }
    
    // Far curve indicator
    if (lr_data.curvatureFar > 0.001) {
        int x = 1400;  // Fixed position for far curve
        drawIcon(x, 520, ICON_CURVE_AHEAD, COLOR_YELLOW);
        drawText("Curve ahead", x - 40, 570, 18, COLOR_YELLOW);
    }
}
```

---

## 6. NPU Core Allocation (6 TOPS)

| Core | Models | Camera | TOPS | Notes |
|------|--------|--------|------|-------|
| **0** | driving_vision (standard) | road + wide_road | 2.0 | Primary driving model |
| **1** | driving_vision (long-range) + SceneSeg | telephoto | 1.5 | Far detection + scene |
| **2** | Policy + YOLO-road + YOLO-stereo_right + PP-LiteSeg | stereo + road | 1.8 | Perception + planning |
| **Total** | | | **5.3** | **0.7 TOPS free** |

### 6.1 Long-Range Model Optimization

```python
# Long-range model uses lower resolution (sufficient for far objects)

LONG_RANGE_MODEL_CONFIG = {
    "input_size": (512, 256),  # Lower res OK for distant objects
    "output_rate_hz": 10,      # 10 Hz sufficient (objects move slowly)
    "max_distance_m": 400,
    "features": [
        "lead_detection_far",    # 30-300m vehicles
        "curve_detection_far",   # 200-1000m road curvature
        "lane_center_far",       # Lane position at distance
    ],
    "npu_core": 1,
    "tops": 1.0,
}
```

---

## 7. Device Tree Configuration

```dts
// arch/arm64/boot/dts/rockchip/rk3576-eop-5camera.dts
/dts-v1/;
/plugin/;

/ {
    // 9.3-inch display (1600x600)
    fragment@0 {
        target = <&dsi0>;
        __overlay__ {
            status = "okay";
            // 1600x600 timing (see DSI_DISPLAY.md)
        };
    };
    
    // Standard cameras (same as RK3588)
    fragment@1 {
        target = <&csi2_dphy0>;
        __overlay__ {
            status = "okay";
            // Road camera (CSI0)
            camera0: camera-module@0 {
                compatible = "ovti,ox03c10";
                reg = <0>;
                lens-focal-length = <8>;
                fov-horizontal = <11000>;
                status = "okay";
            };
        };
    };
    
    fragment@2 {
        target = <&csi2_dphy1>;
        __overlay__ {
            status = "okay";
            // Wide road camera (CSI1)
            camera1: camera-module@0 {
                compatible = "ovti,ox03c10";
                reg = <0>;
                lens-focal-length = <8>;
                fov-horizontal = <11000>;
                status = "okay";
            };
        };
    };
    
    // Stereo pair (CSI2 + CSI3)
    fragment@3 {
        target = <&csi2_dphy2>;
        __overlay__ {
            status = "okay";
            // Stereo left
            camera2: camera-module@0 {
                compatible = "ovti,ox03c10";
                reg = <0>;
                lens-focal-length = <8>;
                status = "okay";
            };
        };
    };
    
    fragment@4 {
        target = <&csi2_dphy3>;
        __overlay__ {
            status = "okay";
            // Stereo right
            camera3: camera-module@0 {
                compatible = "ovti,ox03c10";
                reg = <0>;
                lens-focal-length = <8>;
                status = "okay";
            };
        };
    };
    
    // NEW: Telephoto camera (CSI4)
    fragment@5 {
        target = <&csi2_dphy4>;
        __overlay__ {
            status = "okay";
            // Telephoto 16mm for long-range
            camera4: camera-module@0 {
                compatible = "ovti,ox03c10";
                reg = <0>;
                lens-focal-length = <16>;     // 16mm telephoto
                fov-horizontal = <3500>;       // 35° HFOV
                fov-vertical = <2200>;         // 22° VFOV
                focus-mode = "infinity";       // Far focus
                crop-width = <1920>;           // 1080p output
                crop-height = <1080>;
                status = "okay";
            };
        };
    };
};
```

---

## 8. EOP Parameters

```cpp
// Add to common/params_keys.h

// Platform identification
{"EOPPlatform", {PERSISTENT, STRING, "rk3576"}},
{"EOPCameraCount", {PERSISTENT, INT, "5"}},
{"EOPTelephotoEnabled", {PERSISTENT, BOOL, "1"}},

// Display
{"EOPDisplayWidth", {PERSISTENT, INT, "1600"}},
{"EOPDisplayHeight", {PERSISTENT, INT, "600"}},
{"EOPDisplayAspectRatio", {PERSISTENT, STRING, "8:3"}},

// Long-range model
{"EOPLongRangeEnabled", {PERSISTENT, BOOL, "1"}},
{"EOPLongRangeMaxDistance", {PERSISTENT, FLOAT, "300.0"}},
{"EOPLongRangeRateHz", {PERSISTENT, INT, "10"}},

// Enhanced VTSC
{"EOPVTSCFarEnabled", {PERSISTENT, BOOL, "1"}},
{"EOPVTSCFarRange", {PERSISTENT, FLOAT, "500.0"}},
{"EOPVTSCFarDecel", {PERSISTENT, FLOAT, "1.5"}},  // gentler

// Far lead detection
{"EOPFarLeadEnabled", {PERSISTENT, BOOL, "1"}},
{"EOPFarLeadMinDistance", {PERSISTENT, FLOAT, "150.0"}},
{"EOPFarLeadMaxDistance", {PERSISTENT, FLOAT, "400.0"}},    
    
    // RTK GPS (RK3576)
    {"EOPRTKEnabled", {PERSISTENT, BOOL, "1"}},
    {"EOPNTRIPCaster", {PERSISTENT, STRING, ""}},
    {"EOPNTRIPMount", {PERSISTENT, STRING, ""}},
```

---

## 9. Use Cases

### 9.1 Highway Cruising (Primary)

```
SCENARIO: 120 km/h highway, clear weather

Standard Model (0-150m):
- Lane centering active
- Lead vehicle at 80m following
- Road edges detected

Telephoto Model (150-300m):
- Lead vehicle detected at 280m
- Curve in road visible at 350m
- Traffic building at 350m

Result:
- VTSC begins gentle decel at 350m (1.5 m/s²)
- Smooth speed reduction before curve
- Early lane change recommendation if traffic ahead
```

### 9.2 Mountain Roads

```
SCENARIO: Winding mountain highway

Telephoto advantage:
- See curve sequence 500m ahead
- Plan optimal speed through multiple turns
- Detect oncoming traffic around blind corners

Safety improvement:
- No surprise sharp turns
- Optimal racing line (within lane)
- Early slowing for decreasing radius turns
```

---

## 10. Comparison Summary

| Feature | RK3588 (4 cam) | RK3576 (5 cam) | Benefit |
|---------|---------------|----------------|---------|
| **Cameras** | 4× (OX03C10 + GC4653) | 5× (OX03C10 + GC4653) | Long-range vision |
| **Wide Camera** | 8mm | **1.7mm, 150° FOV** | Better peripheral |
| **Stereo** | 3.6mm lenses, 80mm baseline | **3.6mm lenses, 160mm baseline** | 2× depth accuracy |
| **GPS** | NEO-M8U (1.5m, UDR) | **ZED-F9P RTK (2cm)** | Lane-level accuracy |
| **Stereo Range** | 0-80m | 0-160m | Better long-range depth (2×)
| **Max Detection** | 150m | 300m | 2× farther |
| **VTSC Range** | 250m | 500m | Earlier curve detection |
| **Display** | 7-inch 1024×600 | 9.3-inch 1600×600 | More UI space |
| **NPU** | 6 TOPS | 6 TOPS | Same performance |
| **Use Case** | General ADAS | Highway premium | Long-distance comfort |

---

## 11. Tracking Status

| Component | Status | Note |
|-----------|--------|------|
| RK3576 DTS (5 camera) | 📋 Planned | Device tree with CSI4 |
| 160mm Stereo Calibration | 📋 Planned | Wider baseline calibration |
| 16mm Lens Calibration | 📋 Planned | FOV and focus optimization |
| Long-Range Model | 📋 Planned | 10Hz lightweight model |
| Dual-Model Fusion | 📋 Planned | controlsd integration |
| 9.3-inch UI | 📋 Planned | Long-range indicators |
| Enhanced VTSC | 📋 Planned | 500m range support |
| ZED-F9P RTK GPS | 🏗️ Design | UART1 (GPIO0) + EC25 NTRIP |
