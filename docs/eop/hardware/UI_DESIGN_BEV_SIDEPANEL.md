# UI Design: Main-Left + BEV Side Panel (Right)

> **Display:** 9.3-inch 1600×600  
> **Layout:** Main 1024×600 (left) + BEV 576×600 (right side panel)  
> **Status:** Design Document Only

---

## 1. Layout Overview

```
1600×600 Total Resolution
┌───────────────────────────────────────────────────────────────────┐
│                                                                   │
│   MAIN PANEL (1024×600)          │   BEV SIDE PANEL (576×600)    │
│   ┌──────────────────────────┐   │   ┌────────────────────────┐  │
│   │                          │   │   │                        │  │
│   │   Camera View            │   │   │   BIRD'S EYE VIEW      │  │
│   │   (Road/Wide/Tele)       │   │   │                        │  │
│   │                          │   │   │   ┌───────┐            │  │
│   │   • Path overlay         │   │   │   │  Car  │            │  │
│   │   • Lane lines           │   │   │   │   ▲   │            │  │
│   │   • Lead vehicles        │   │   │   └───┬───┘            │  │
│   │   • Road edges           │   │   │       │                │  │
│   │                          │   │   │   [===]====            │  │
│   │                          │   │   │   Lanes & Objects      │  │
│   │                          │   │   │   (top-down view)      │  │
│   │                          │   │   │                        │  │
│   └──────────────────────────┘   │   └────────────────────────┘  │
│                                  │                               │
│   ┌──────────────────────────┐   │   ┌────────────────────────┐  │
│   │   HUD Overlay            │   │   │   CONTEXT INFO         │  │
│   │   • Speed                │   │   │   • Distance to lead   │  │
│   │   • Set speed            │   │   │   • Lane position      │  │
│   │   • ADAS status          │   │   │   • Surrounding objs   │  │
│   │   • Alerts               │   │   │   • Path confidence    │  │
│   └──────────────────────────┘   │   └────────────────────────┘  │
│                                  │                               │
└──────────────────────────────────┴───────────────────────────────┘
         1024px (64%)                      576px (36%)
```

---

## 2. Panel Specifications

### 2.1 Main Panel (Left) - 1024×600

**Primary Content:**
- **Camera View:** 1024×480 (80% height)
  - Main driving camera (Road/Wide/Telephoto)
  - Path overlay (red/blue path lines)
  - Lane line visualization
  - Lead vehicle bounding boxes
  - Road edge detection
  
- **HUD Overlay:** 1024×120 (20% height)
  - Current speed (large)
  - Set speed / speed limit
  - ADAS feature status icons
  - Alert messages

**Same as 7-inch display** - No changes needed

### 2.2 BEV Side Panel (Right) - 576×600

**Two Sections:**

#### Upper: BEV Visualization (576×400, 67%)
```
┌────────────────────────┐
│    BIRD'S EYE VIEW     │
│      (576×400)         │
│                        │
│     ┌─────────┐        │
│     │  Road   │        │
│     │   ▲     │        │
│     │   │     │        │
│     │ [Car]   │        │
│     │  ███    │        │
│     │  L R    │        │
│     └─────────┘        │
│                        │
│  [Lane markings]       │
│  [Detected objects]    │
│  [Path prediction]     │
└────────────────────────┘
```

#### Lower: Context Data (576×200, 33%)
```
┌────────────────────────┐
│     CONTEXT DATA       │
│      (576×200)         │
│                        │
│  Lead Vehicle:         │
│  ├── Distance: 45m     │
│  ├── Rel. Speed: -2    │
│  └── Confidence: 92%   │
│                        │
│  Lane Position:        │
│  ├── Offset: 0.12m L   │
│  └── Heading: 0.5°     │
│                        │
│  Path Confidence: 87%  │
└────────────────────────┘
```

---

## 3. BEV (Bird's Eye View) Design

### 3.1 Coordinate Transformation

```
Camera View (Front)          BEV View (Top-Down)
     ┌───┐                       ┌───────────┐
     │ ▲ │                       │    ▲      │
     │ │ │                       │    │      │
     │ │ │    ─────────►         │ [Car]     │
     │ │ │                       │  █████    │
     │Car│                       │ L │ │ R   │
     └───┘                       └───────────┘
     
World Coordinates (X, Y, Z) → BEV Coordinates (X', Y')

Transformation:
- X' = X (lateral, left/right)
- Y' = -Z (longitudinal, forward/back, inverted)
- Ignore Y (height) for ground plane projection
```

### 3.2 BEV Rendering Layers

```cpp
enum class BEVLayer {
    BACKGROUND,      // Road surface, lane markings
    STATIC_OBJECTS,  // Traffic signs, poles, barriers
    DYNAMIC_OBJECTS, // Vehicles, pedestrians, bikes
    PREDICTION,      // Path prediction, intent
    EGO_VEHICLE,     // Own car (centered)
    OVERLAYS         // Alerts, highlights
};

struct BEVRenderConfig {
    // View parameters
    float view_range_m = 100.0f;      // How far ahead to show
    float view_width_m = 20.0f;       // Lane width × 2
    
    // Zoom levels
    float zoom_highway = 150.0f;      // Longer view at speed
    float zoom_urban = 60.0f;         // Closer view in city
    float zoom_parking = 30.0f;       // Very close for parking
    
    // Colors
    QColor lane_color = QColor(255, 255, 0, 180);      // Yellow lanes
    QColor path_color = QColor(0, 255, 0, 200);        // Green path
    QColor object_fill = QColor(255, 100, 100, 150);   // Red objects
    QColor object_border = QColor(255, 0, 0, 255);     // Red border
};
```

### 3.3 BEV Visual Elements

#### Lane Markings
```
┌────────────────────────┐
│      Lane Width        │
│    ←─── 3.5m ───→      │
│                        │
│  ════════════════      │  ← Left lane marking (double = solid)
│         ▲              │
│        [Car]           │  ← Ego vehicle (centered)
│         │              │
│  ─ ─ ─ ─ ─ ─ ─ ─ ─     │  ← Right lane marking (dashed)
│                        │
│    ←── 3.5m ──→        │
└────────────────────────┘
```

#### Object Representation
```
Vehicle (from BEV):
┌────────────┐
│  ┌──────┐  │  ← Vehicle bounding box
│  │██████│  │     (actual width/length)
│  │██████│  │
│  │██████│  │
│  └──────┘  │
│     ▲      │  ← Velocity vector (direction + magnitude)
│     │      │
└────────────┘

Different object types:
┌──────────┬──────────┬──────────┐
│  [Car]   │ [Bike]   │ [Ped]    │
│  ██████  │   ██     │    ●     │
│  ██████  │   ██     │          │
│  ██████  │          │          │
└──────────┴──────────┴──────────┘
  (Large)    (Small)    (Dot)
```

#### Path Prediction Visualization
```
┌────────────────────────┐
│                        │
│  Ego Path (Green):     │
│  ═══════╲              │  ← Past path (solid)
│         ╲              │
│          ╲             │
│           ╲═══════     │  ← Predicted path (dashed/dotted)
│                        │
│  Alternative (Blue):   │
│  ─ ─ ─ ─ ╱             │  ← Lane change option
│         ╱              │
│        ╱               │
│       ╱                │
│                        │
└────────────────────────┘
```

---

## 4. Data Sources for BEV

### 4.1 Required Inputs

```python
class BEVDataAggregator:
    """Collects data from multiple sources for BEV visualization."""
    
    def __init__(self):
        self.sources = {
            # From pathd/modeld
            'lane_lines': sm['modelV2'].laneLines,
            'road_edges': sm['modelV2'].roadEdges,
            'ego_path': sm['modelV2'].position,
            
            # From gridd
            'depth_map': sm['depthMap'],
            'detected_objects': sm['detectedObjects'],
            
            # From controlsd
            'planned_path': sm['longitudinalPlan'].positions,
            
            # From carState
            'yaw_rate': sm['carState'].yawRate,
            'speed': sm['carState'].vEgo,
            
            # From MAPD (optional enhancement)
            'lane_geometry': sm['mapData'].laneGeometry,
        }
```

### 4.2 Object Fusion for BEV

```python
def fuse_objects_for_bev(self):
    """Combine camera detection + depth + model outputs."""
    
    objects = []
    
    # From YOLO (stereo camera)
    for det in self.yolo_detections:
        obj = {
            'type': det.class_label,      # car, bike, pedestrian
            'position': det.position_3d,   # (x, y, z) in camera frame
            'dimensions': det.dimensions,  # (w, h, l)
            'confidence': det.confidence,
            'source': 'vision',
        }
        objects.append(obj)
    
    # From depth-based clustering
    for cluster in self.depth_clusters:
        # Check if already detected by YOLO
        if not self.overlaps_with_yolo(cluster):
            obj = {
                'type': 'unknown',
                'position': cluster.center,
                'dimensions': cluster.dimensions,
                'confidence': cluster.confidence,
                'source': 'depth',
            }
            objects.append(obj)
    
    # Transform all to BEV coordinates
    for obj in objects:
        obj['bev_position'] = self.camera_to_bev(obj['position'])
    
    return objects
```

---

## 5. Context Data Panel (Bottom of Side Panel)

### 5.1 Dynamic Information Display

```
┌────────────────────────┐
│  LEAD VEHICLE          │
│  ├─ Distance:    45m   │
│  ├─ Rel. Speed:  -2    │
│  └─ Confidence:  92%   │
├────────────────────────┤
│  LANE POSITION         │
│  ├─ Offset:     12cm L │
│  ├─ Heading:    0.5°   │
│  └─ Curvature:  0.002  │
├────────────────────────┤
│  PATH CONFIDENCE       │
│  [████████░░] 87%      │
└────────────────────────┘
```

### 5.2 Alternative Layout (Simpler)

```
┌────────────────────────┐
│  Distance to Lead      │
│     45 m               │
│  ─────────────────     │
│  Lane Offset           │
│     12 cm Left         │
│  ─────────────────     │
│  Path Quality          │
│     87%                │
│  ─────────────────     │
│  Objects Detected      │
│     3                  │
└────────────────────────┘
```

---

## 6. Comparison with 7-inch Display

### 6.1 7-inch (1024×600) - No Side Panel

```
┌────────────────────────┐
│                        │
│   Camera View          │
│   (Full 1024×480)      │
│                        │
│   • Path overlay       │
│   • Lane lines         │
│   • Objects (boxes)    │
│                        │
├────────────────────────┤
│   HUD                  │
│   (1024×120)           │
└────────────────────────┘

BEV Info: Condensed in HUD or not shown
```

### 6.2 9.3-inch (1600×600) - With BEV Side Panel

```
┌──────────────────────────────┬────────────────┐
│                              │                │
│   Camera View (1024×480)     │  BEV (576×400) │
│                              │                │
│   • Path overlay             │  • Top-down    │
│   • Lane lines               │  • Objects     │
│   • Objects (boxes)          │  • Lane geom   │
│                              │                │
├──────────────────────────────┼────────────────┤
│   HUD (1024×120)             │  Data (576×200)│
│                              │                │
└──────────────────────────────┴────────────────┘

Advantage: Spatial understanding from BEV perspective
```

---

## 7. Design Rationale

### Why BEV Instead of Trip Stats?

| Aspect | Trip Stats | BEV (Bird's Eye View) |
|--------|------------|----------------------|
| **Safety** | Informational | **Safety-critical** |
| **Real-time** | Updates slowly | **Continuous updates** |
| **Spatial** | No spatial info | **3D spatial awareness** |
| **Unique Value** | Can see in menu | **Only available here** |
| **9.3-inch Justification** | Nice to have | **Makes large display essential** |

### Key Benefits of BEV Side Panel:

1. **Spatial Understanding**
   - See relationship between ego car and surroundings
   - Understand lane positioning at a glance
   - Better than front-view for some scenarios

2. **Object Tracking**
   - Track objects moving laterally
   - See vehicles in blind spots
   - Monitor surrounding traffic flow

3. **Path Verification**
   - Confirm planned path is clear
   - See upcoming lane changes visually
   - Validate model predictions

4. **Safety Enhancement**
   - 360° awareness (front camera + BEV context)
   - Detect objects outside front camera FOV
   - Better depth perception

---

## 8. Open Design Questions

### Q1: Should BEV rotate with vehicle heading?
- **Option A:** Fixed orientation (North up) - like map
- **Option B:** Rotating (heading up) - like forward view
- **Recommendation:** Option B (heading up) - consistent with forward camera

### Q2: How far ahead to render?
- **Option A:** Fixed 100m
- **Option B:** Speed-dependent (faster = further view)
- **Recommendation:** Speed-dependent with zoom levels

### Q3: Show historical path?
- **Option A:** Show last 5 seconds of driven path
- **Option B:** Only show prediction forward
- **Recommendation:** Show brief history (2-3 seconds) for context

### Q4: Object persistence?
- **Option A:** Only show currently detected objects
- **Option B:** Fade out objects after losing detection
- **Recommendation:** Fade out over 1-2 seconds (smooth disappearance)

---

## 9. Summary

### Final Layout Specification

```
┌───────────────────────────────────────────────────────────────────┐
│  MAIN PANEL                    │  BEV SIDE PANEL                  │
│  (1024×600) 64%                │  (576×600) 36%                   │
│                                │                                  │
│  ┌────────────────────────┐    │  ┌────────────────────────┐      │
│  │                        │    │  │  BIRD'S EYE VIEW       │      │
│  │  Camera + Path Overlay │    │  │  (576×400, 67%)        │      │
│  │                        │    │  │                        │      │
│  │  Primary driving view  │    │  │  Top-down perspective  │      │
│  │                        │    │  │  of surrounding area   │      │
│  └────────────────────────┘    │  │  with objects & lanes  │      │
│  ┌────────────────────────┐    │  └────────────────────────┘      │
│  │  HUD                   │    │  ┌────────────────────────┐      │
│  │  Speed, alerts, status │    │  │  CONTEXT DATA          │      │
│  └────────────────────────┘    │  │  (576×200, 33%)        │      │
│                                │  │                        │      │
│                                │  │  Lead distance, lane   │      │
│                                │  │  offset, confidence    │      │
│                                │  └────────────────────────┘      │
└────────────────────────────────┴──────────────────────────────────┘
```

### Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| **Main position** | Left | Natural reading order, matches 7-inch |
| **Side panel position** | Right | BEV on right feels like "co-pilot view" |
| **Side panel content** | BEV | Safety-critical, spatial awareness |
| **BEV orientation** | Heading up | Consistent with forward camera |
| **View range** | Speed-dependent | Relevant info at all speeds |
| **History** | 2-3 seconds | Context without clutter |
| **Object fade** | 1-2 seconds | Smooth, non-jarring |

### Next Steps (Future Implementation)

1. **P0:** BEV coordinate transformation math
2. **P1:** Basic BEV rendering (lanes, ego car)
3. **P2:** Object projection and rendering
4. **P3:** Context data panel
5. **P4:** Polish (animations, transitions, anti-aliasing)

---

**Status:** Design Complete ✓  
**Implementation:** Not Started (design only)  
**Priority:** P2 (after core features complete)
