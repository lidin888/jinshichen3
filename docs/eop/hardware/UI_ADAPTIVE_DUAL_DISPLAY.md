# Adaptive UI Design: 7-inch vs 9.3-inch Display

> **Displays:** RK3588 (7" 1024×600) + RK3576 (9.3" 1600×600)  
> **Layout:** Main-Left (1024×600) + BEV Side Panel-Right (576×600) on 9.3"  
> **Goal:** Single UI codebase, optimal experience on both displays

---

## 1. Display Analysis

### Physical Comparison

| Metric | RK3588 (7-inch) | RK3576 (9.3-inch) | Difference |
|--------|-----------------|-------------------|------------|
| **Resolution** | 1024×600 | 1600×600 | +576px width |
| **Aspect Ratio** | 1.71:1 (16:9) | 2.67:1 (Ultrawide) | +56% wider |
| **Physical Width** | ~154mm | ~212mm | +58mm |
| **Physical Height** | ~90mm | ~80mm | -10mm |
| **PPI** | ~170 PPI | ~170 PPI | Same |

### Visual Layout Comparison

```
9.3-inch (1600×600) - RK3576
┌───────────────────────────────────────────────────────────────────┐
│                                                                   │
│  ┌──────────────────────────────┐  ┌───────────────────────────┐  │
│  │                              │  │                           │  │
│  │   MAIN PANEL (1024×600)      │  │   BEV SIDE PANEL          │  │
│  │                              │  │   (576×600)               │  │
│  │   Camera View                │  │                           │  │
│  │   (1024×480, 80%)            │  │   BIRD'S EYE VIEW         │  │
│  │                              │  │   (576×400, 67%)          │  │
│  │   • Path overlay             │  │                           │  │
│  │   • Lane lines               │  │   Top-down perspective    │  │
│  │   • Lead vehicles            │  │   • Lane geometry         │  │
│  │   • Road edges               │  │   • Detected objects      │  │
│  │                              │  │   • Predicted path        │  │
│  │                              │  │   • Ego vehicle           │  │
│  │                              │  │                           │  │
│  ├──────────────────────────────┤  ├───────────────────────────┤  │
│  │   HUD (1024×120, 20%)        │  │   CONTEXT DATA            │  │
│  │                              │  │   (576×200, 33%)          │  │
│  │   • Speed                    │  │                           │  │
│  │   • Set speed                │  │   • Distance to lead      │  │
│  │   • ADAS status              │  │   • Lane offset           │  │
│  │   • Alerts                   │  │   • Path confidence       │  │
│  └──────────────────────────────┘  └───────────────────────────┘  │
│                                    │                              │
└────────────────────────────────────┴──────────────────────────────┘
              1024px (64%)                    576px (36%)

7-inch (1024×600) - RK3588
┌─────────────────────────────────────────┐
│                                         │
│   MAIN PANEL ONLY                       │
│   (1024×600)                            │
│                                         │
│   Camera View (1024×480)                │
│   • Path overlay                        │
│   • Lane lines                          │
│   • Objects (boxes)                     │
│                                         │
├─────────────────────────────────────────┤
│   HUD (1024×120)                        │
│   • Speed, alerts, status               │
│   • (Condensed info only)               │
└─────────────────────────────────────────┘

BEV Info: Not shown (or condensed in HUD overlay)
```

---

## 2. Layout Architecture

### 2.1 Adaptive Layout System

```cpp
// selfdrive/ui/layout_adaptive.h

enum class DisplayProfile {
    STANDARD_7INCH,    // 1024×600 - Main only
    ULTRAWIDE_9_3INCH  // 1600×600 - Main + BEV Side Panel
};

class AdaptiveLayout {
public:
    static DisplayProfile detectProfile() {
        int width = QGuiApplication::primaryScreen()->size().width();
        if (width >= 1500) {
            return DisplayProfile::ULTRAWIDE_9_3INCH;
        }
        return DisplayProfile::STANDARD_7INCH;
    }
    
    struct LayoutConfig {
        int mainPanelWidth = 1024;
        int mainPanelHeight = 600;
        int sidePanelWidth = 0;      // 0 for 7-inch, 576 for 9.3-inch
        int sidePanelHeight = 600;
        int totalWidth = 1024;
        bool hasBEVPanel = false;
    };
    
    static LayoutConfig getConfig(DisplayProfile profile) {
        switch (profile) {
            case DisplayProfile::STANDARD_7INCH:
                return {1024, 600, 0, 600, 1024, false};
            case DisplayProfile::ULTRAWIDE_9_3INCH:
                // 1600 - 1024 = 576px side panel
                return {1024, 600, 576, 600, 1600, true};
        }
        return {1024, 600, 0, 600, 1024, false};
    }
};
```

### 2.2 Main Container Structure

```cpp
// selfdrive/ui/qt/onroad/onroad_home.h

class OnroadHome : public QWidget {
    Q_OBJECT
public:
    explicit OnroadHome(QWidget* parent = nullptr);
    
private:
    // Main panel (always visible, same on both displays)
    MainPanel* mainPanel;          // 1024×600
    
    // BEV Side Panel (only on 9.3-inch)
    BEVSidePanel* bevPanel = nullptr;   // 576×600
    
    DisplayProfile profile;
    
    void setupLayout();
};
```

### 2.3 Panel Layout Details

```cpp
// selfdrive/ui/qt/onroad/main_panel.h

class MainPanel : public QWidget {
    Q_OBJECT
public:
    explicit MainPanel(QWidget* parent = nullptr);
    
private:
    // Camera view area (1024×480)
    CameraWidget* cameraView;      // Main camera feed
    PathOverlay* pathOverlay;      // Driving path/lanes overlay
    ObjectOverlay* objectOverlay;  // Detected objects boxes
    
    // HUD area (1024×120)
    HUDWidget* hud;                // Speed, status, alerts
};

// selfdrive/ui/qt/onroad/bev_sidepanel.h

class BEVSidePanel : public QWidget {
    Q_OBJECT
public:
    explicit BEVSidePanel(QWidget* parent = nullptr);
    
private:
    // BEV visualization (576×400, top 67%)
    BEVWidget* bevView;            // Bird's Eye View
    
    // Context data (576×200, bottom 33%)
    ContextDataWidget* contextData; // Distance, offset, confidence
};
```

---

## 3. BEV Side Panel Design

### 3.1 BEV Widget (576×400)

Top-down perspective of ego vehicle and surroundings.

```cpp
class BEVWidget : public QOpenGLWidget {
    Q_OBJECT
public:
    explicit BEVWidget(QWidget* parent = nullptr);
    
    void updateBEVData(const BEVData& data);
    
protected:
    void paintGL() override;
    void resizeGL(int w, int h) override;
    
private:
    // Rendering layers
    void renderBackground();       // Road surface
    void renderLaneLines();        // Lane markings
    void renderRoadEdges();        // Road boundaries
    void renderPredictedPath();    // Planned trajectory
    void renderDetectedObjects();  // Vehicles, bikes, pedestrians
    void renderEgoVehicle();       // Own car (centered)
    
    // View parameters
    float viewRangeM = 100.0f;     // How far ahead (speed-dependent)
    float viewWidthM = 20.0f;      // Total view width
    bool headingUp = true;         // Rotate with vehicle heading
    
    // Colors
    QColor laneColor = QColor(255, 200, 0, 200);      // Yellow lanes
    QColor pathColor = QColor(0, 255, 100, 220);      // Green path
    QColor objectCar = QColor(255, 80, 80, 180);      // Red cars
    QColor objectBike = QColor(255, 165, 0, 180);     // Orange bikes
    QColor objectPed = QColor(100, 200, 255, 180);    // Blue pedestrians
};
```

### 3.2 BEV Visual Elements

#### Lane Representation
```
┌────────────────────────┐
│                        │
│    ═══════════════     │  ← Left lane (solid = same direction)
│         ▲              │
│        [▓▓▓]           │  ← Ego vehicle (centered)
│         │              │
│    ─ ─ ─ ─ ─ ─ ─ ─     │  ← Right lane (dashed = boundary)
│                        │
│    ←── 20m total ──→   │
│                        │
└────────────────────────┘
```

#### Object Representation
```
┌────────────────────────┐
│                        │
│       [Car ahead]      │
│         ██████         │
│         ██████         │
│         ██████         │
│            ↑           │  ← Velocity vector
│                        │
│         [▓▓▓]          │  ← Ego vehicle
│                        │
│  [Bike]        [Ped]   │
│    ██            ●     │
│    ██                  │
└────────────────────────┘
```

#### Path Prediction
```
┌────────────────────────┐
│                        │
│  Ego Path:             │
│  ═══════╲              │  ← Past path (solid)
│         ╲              │
│          ╲             │
│           ╲═══════     │  ← Predicted (dashed)
│                        │
│  Alternative:          │
│  ─ ─ ─ ─ ╱             │  ← Lane change option
│         ╱              │
│        ╱               │
└────────────────────────┘
```

### 3.3 Context Data Widget (576×200)

```cpp
class ContextDataWidget : public QWidget {
    Q_OBJECT
public:
    explicit ContextDataWidget(QWidget* parent = nullptr);
    
private:
    // Lead vehicle info
    QLabel* leadDistance;     // "45 m"
    QLabel* leadRelSpeed;     // "-2 km/h"
    QLabel* leadConfidence;   // "92%"
    
    // Lane position
    QLabel* laneOffset;       // "12 cm Left"
    QLabel* laneHeading;      // "0.5°"
    
    // Path quality
    QProgressBar* pathConfidence;  // "87%" progress bar
    
    // Object count
    QLabel* objectCount;      // "3 objects"
};
```

**Layout:**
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
│                        │
│  Objects: 3            │
└────────────────────────┘
```

---

## 4. Data Sources

### 4.1 BEV Data Aggregation

```python
class BEVDataAggregator:
    """Collects data from multiple sources for BEV visualization."""
    
    def __init__(self):
        self.sources = {
            # From modeld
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
        }
```

### 4.2 Coordinate Transformation

```cpp
// Camera coordinates (X=right, Y=down, Z=forward)
// to BEV coordinates (X'=right, Y'=forward)

QPointF cameraToBEV(const QVector3D& cameraPos) {
    // X' = X (lateral)
    // Y' = -Z (longitudinal, flip forward to up)
    return QPointF(cameraPos.x(), -cameraPos.z());
}

QPointF worldToBEV(const QVector3D& worldPos, const QQuaternion& egoOrientation) {
    // Transform to ego-relative coordinates
    QVector3D relative = egoOrientation.inverted() * worldPos;
    return cameraToBEV(relative);
}
```

---

## 5. 7-inch Display (No BEV Panel)

### 5.1 Condensed BEV Info in HUD

On 7-inch display, BEV information is not shown (or optionally in condensed form):

```cpp
class HUDWidget : public QWidget {
    // ... existing elements ...
    
    // Optional: Mini BEV overlay (corner of camera view)
    MiniBEVWidget* miniBEV = nullptr;  // Only if space permits
    
    // Or: Text-based distance/lane info
    QLabel* condensedLeadInfo;     // "45m"
    QLabel* condensedLaneInfo;     // "| 12cm |"
};
```

### 5.2 Layout Comparison

| Element | 7-inch (1024×600) | 9.3-inch (1600×600) |
|---------|-------------------|---------------------|
| Camera View | 1024×480 | 1024×480 |
| HUD | 1024×120 | 1024×120 |
| BEV Panel | ❌ None | ✅ 576×600 |
| BEV View | ❌ N/A | 576×400 |
| Context Data | ❌ N/A | 576×200 |

---

## 6. Visual Design

### 6.1 Color Scheme

```cpp
// BEV color palette
namespace BEVColors {
    constexpr QColor ROAD_SURFACE(40, 40, 40, 255);        // Dark gray
    constexpr QColor LANE_SOLID(255, 200, 0, 200);         // Yellow
    constexpr QColor LANE_DASHED(255, 255, 255, 180);      // White
    constexpr QColor ROAD_EDGE(200, 200, 200, 150);        // Light gray
    constexpr QColor PATH_CURRENT(0, 255, 100, 220);       // Green
    constexpr QColor PATH_ALTERNATE(100, 150, 255, 180);   // Blue
    constexpr QColor OBJ_CAR(255, 80, 80, 180);            // Red
    constexpr QColor OBJ_BIKE(255, 165, 0, 180);           // Orange
    constexpr QColor OBJ_PEDESTRIAN(100, 200, 255, 180);   // Cyan
    constexpr QColor EGO_VEHICLE(0, 200, 255, 255);        // Bright cyan
}
```

### 6.2 Styling

```css
/* sidepanel_style.qss */

BEVSidePanel {
    background-color: #1a1a1a;
    border-left: 2px solid #333;
}

BEVWidget {
    background-color: #222;
    border-bottom: 1px solid #333;
}

ContextDataWidget {
    background-color: #1a1a1a;
    color: white;
    font-family: "Noto Sans";
    font-size: 14px;
}

ContextDataWidget QLabel {
    color: #cccccc;
}

ContextDataWidget QLabel[value="highlight"] {
    color: #00ff64;
    font-weight: bold;
}
```

---

## 7. Implementation Strategy

### 7.1 Display Detection

```cpp
// selfdrive/ui/main.cc

int main(int argc, char *argv[]) {
    QApplication app(argc, argv);
    
    // Auto-detect display profile
    auto profile = AdaptiveLayout::detectProfile();
    auto config = AdaptiveLayout::getConfig(profile);
    
    LOGW("Display: %s (%dx%d, BEV panel: %s)", 
         profile == DisplayProfile::ULTRAWIDE_9_3INCH ? "9.3-inch" : "7-inch",
         config.totalWidth, config.mainPanelHeight,
         config.hasBEVPanel ? "yes" : "no");
    
    MainWindow w(profile);
    w.show();
    
    return app.exec();
}
```

### 7.2 Conditional BEV Panel Creation

```cpp
// selfdrive/ui/qt/onroad/onroad_home.cc

void OnroadHome::setupLayout() {
    auto config = AdaptiveLayout::getConfig(profile);
    
    QHBoxLayout* mainLayout = new QHBoxLayout(this);
    mainLayout->setSpacing(0);
    mainLayout->setContentsMargins(0, 0, 0, 0);
    
    // Main panel (all displays)
    mainPanel = new MainPanel(this);
    mainPanel->setFixedSize(config.mainPanelWidth, config.mainPanelHeight);
    mainLayout->addWidget(mainPanel);
    
    // BEV side panel (9.3-inch only)
    if (config.hasBEVPanel) {
        bevPanel = new BEVSidePanel(this);
        bevPanel->setFixedSize(config.sidePanelWidth, config.sidePanelHeight);
        mainLayout->addWidget(bevPanel);
    }
}
```

### 7.3 Data Update Loop

```cpp
// selfdrive/ui/qt/onroad/bev_sidepanel.cc

void BEVSidePanel::update(const SubMaster& sm) {
    // Update BEV visualization at 10 Hz
    if (sm.updated("modelV2") || sm.updated("gridd")) {
        BEVData data;
        
        // Extract lane lines
        auto model = sm["modelV2"].getModelV2();
        data.laneLines = extractLaneLines(model);
        data.roadEdges = extractRoadEdges(model);
        
        // Extract objects
        auto gridd = sm["gridd"].getGridd();
        data.objects = extractObjects(gridd);
        
        // Extract path
        auto plan = sm["longitudinalPlan"].getLongitudinalPlan();
        data.plannedPath = extractPath(plan);
        
        // Ego state
        auto carState = sm["carState"].getCarState();
        data.yawRate = carState.getYawRate();
        data.speed = carState.getVEgo();
        
        bevView->updateBEVData(data);
    }
    
    // Update context data at 5 Hz
    if (sm.updated("gridd")) {
        ContextData ctx;
        // ... populate context data ...
        contextData->update(ctx);
    }
}
```

---

## 8. Design Rationale

### Why BEV for Side Panel?

| Aspect | Trip Stats | BEV (Bird's Eye View) |
|--------|------------|----------------------|
| **Safety** | Informational | **Safety-critical** |
| **Real-time** | Updates slowly | **Continuous updates** |
| **Spatial** | No spatial info | **3D spatial awareness** |
| **Unique Value** | Can see in menu | **Only available here** |
| **9.3" Justification** | Nice to have | **Makes large display essential** |

### Key Benefits

1. **Spatial Understanding** - See ego-surroundings relationship
2. **Object Tracking** - Track lateral movements, blind spots
3. **Path Verification** - Confirm planned path is clear
4. **Safety Enhancement** - 360° awareness with front camera
5. **Depth Perception** - Better than front view alone

---

## 9. Open Design Questions

### Q1: Should BEV rotate with vehicle heading?
- **Option A:** Fixed orientation (North up)
- **Option B:** Rotating (heading up) ← **Recommended**
- **Rationale:** Consistent with forward camera perspective

### Q2: How far ahead to render?
- **Option A:** Fixed 100m
- **Option B:** Speed-dependent ← **Recommended**
  - Highway (80+ km/h): 150m
  - Urban (30-80 km/h): 60m
  - Parking (<30 km/h): 30m

### Q3: Show historical path?
- **Option A:** Show last 5 seconds
- **Option B:** Only prediction forward
- **Option C:** Brief history (2-3 sec) ← **Recommended**

### Q4: Object persistence?
- **Option A:** Instant disappear
- **Option B:** Fade out over 1-2 sec ← **Recommended**

---

## 10. Summary

### Final Layout

```
┌───────────────────────────────────────────────────────────────────┐
│  MAIN PANEL (1024×600)            │  BEV SIDE PANEL (576×600)    │
│                                   │                              │
│  ┌────────────────────────────┐   │  ┌────────────────────────┐  │
│  │  Camera View (1024×480)    │   │  │  BEV VIEW (576×400)    │  │
│  │  • Path overlay            │   │  │  • Top-down roads      │  │
│  │  • Lane lines              │   │  │  • Lane markings       │  │
│  │  • Objects (bounding boxes)│   │  │  • Detected objects    │  │
│  │                            │   │  │  • Predicted path      │  │
│  └────────────────────────────┘   │  │  • Ego vehicle         │  │
│  ┌────────────────────────────┐   │  └────────────────────────┘  │
│  │  HUD (1024×120)            │   │  ┌────────────────────────┐  │
│  │  • Speed, alerts, status   │   │  │  CONTEXT (576×200)     │  │
│  └────────────────────────────┘   │  │  • Lead distance       │  │
│                                   │  │  • Lane offset         │  │
│                                   │  │  • Path confidence     │  │
│                                   │  └────────────────────────┘  │
└───────────────────────────────────┴──────────────────────────────┘
```

### Implementation Priority

1. **P0:** Adaptive layout system (`AdaptiveLayout`)
2. **P1:** Main panel (identical on both displays)
3. **P2:** BEV widget (coordinate transform, rendering)
4. **P3:** Object/lane rendering in BEV
5. **P4:** Context data panel
6. **P5:** Polish (animations, transitions)

---

**Status:** Design Complete ✓  
**Implementation:** Not Started  
**Priority:** P2 (after core features)
