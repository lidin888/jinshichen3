# Design Document: UI (User Interface)

> **Full Name:** EnhancedOpenPilot User Interface  
> **Platform:** Qt 5 / C++ with OpenGL acceleration  
> **Target:** RK3588 Mali-G610 GPU @ 60 FPS  
> **Last Updated:** 2026-03-15

---

## 1. Objective

The EOP UI provides a high-performance, interactive dashboard optimized for the RK3588's Mali-G610 GPU. It ensures smooth 60 FPS rendering of complex 3D vision overlays, navigation maps, and real-time ADAS status while maintaining isolation from safety-critical control loops.

---

## 2. Technical Architecture

### 2.1 Performance Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Framework** | Qt 5.15 / C++ | UI components and event handling |
| **Rendering** | OpenGL ES 3.2 | Hardware-accelerated graphics |
| **Video** | DMA-BUF + V4L2 | Zero-copy camera display |
| **Fonts** | Noto Sans CJK | Multi-language support |

### 2.2 Safety Isolation

```
┌─────────────────────────────────────────────────────────────────┐
│                    UI ARCHITECTURE                              │
└─────────────────────────────────────────────────────────────────┘

UI Process (selfdrive/ui/)
    ├── Qt Event Loop (60 Hz)
    ├── OpenGL Renderer
    └── Parameter Reads (non-blocking)
            ↕ IPC (cereal/zmq)
Control Process (selfdrive/controls/)
    ├── controlsd (100 Hz)
    └── Safety-critical logic
```

**Key Principle:** UI hangs cannot affect vehicle control.

---

## 3. EOP Panel Design

### 3.1 EOPPanel Structure

Based on `dp_panel` architecture, EOPPanel provides organized access to all EOP features:

```cpp
// selfdrive/ui/qt/offroad/eop_panel.h

class EOPPanel : public ListWidget {
  Q_OBJECT

public:
  explicit EOPPanel(SettingsWindow *parent);

private:
  void add_lateral_section();      // ALCC, DLAT, LCA, SOC, RED
  void add_longitudinal_section(); // TJA, DLON, MSLC
  void add_speed_section();        // VTSC, MTSC
  void add_enhanced_section();     // ELAT, ELON, AEB
  void add_vehicle_section();      // Vehicle-specific
  void add_ui_section();           // Display preferences
  void add_network_section();      // NAVD, MAPD
  
  void updateStates();
  
  // Dynamic toggle pointers for state updates
  ParamControl *lca_toggle = nullptr;
  ParamControl *mslc_toggle = nullptr;
  ButtonParamControl *dlat_mode = nullptr;
  ButtonParamControl *dlon_mode = nullptr;
};
```

### 3.2 Section: Lateral Control

```cpp
void EOPPanel::add_lateral_section() {
  std::vector<std::tuple<QString, QString, QString>> toggle_defs{
    {
      "",
      QString::fromUtf8("🎯 ") + tr("Lateral Control"),
      "",
    },
    {
      "EOPLatALCC",
      tr("Always Lane Centering Control (ALCC)"),
      tr("Keep lateral control active even when longitudinal is disabled."),
    },
    {
      "EOPDLatMode",
      tr("Dynamic Lateral Profile (DLAT)"),
      tr("Automatically switch between Laneful and Laneless modes."),
    },
    {
      "EOPLCAEnabled",
      tr("Lane Change Assist (LCA)"),
      tr("Enable nudgeless automatic lane changes."),
    },
    {
      "EOPDLPCurvesEnabled",
      tr("DLAT Curve Detection"),
      tr("Allow DLAT to switch to Laneless in tight curves."),
    },
  };
  
  // DLAT Mode Selector
  std::vector<QString> dlat_modes{tr("Laneful"), tr("Auto"), tr("Laneless")};
  dlat_mode = new ButtonParamControl("EOPDLatMode", tr("DLAT Mode"),
                                     tr("Laneful - Use lane lines only.\n"
                                        "Auto - Automatically switch based on confidence.\n"
                                        "Laneless - Use end-to-end prediction only."),
                                     "", dlat_modes);
  
  // LCA Gap Evaluation
  auto lca_gap_toggle = new ParamControl("EOPLCAGapEvalEnabled",
                                         tr("LCA Gap Evaluation"),
                                         tr("Only change lanes when safe gap detected."), "", this);
  
  // LCA BSM Integration
  auto lca_bsm_toggle = new ParamControl("EOPLCABSMEnabled",
                                         tr("LCA Use Vehicle BSM"),
                                         tr("Use vehicle's blind spot monitoring if available."), "", this);
  
  // SOC Toggle
  auto soc_toggle = new ParamControl("EOPSOCEnabled",
                                     tr("Smart Offset Control (SOC)"),
                                     tr("Nudge away from large vehicles when passing."), "", this);
  
  // RED Toggle
  auto red_toggle = new ParamControl("EOPREDEnabled",
                                     tr("Road Edge Detection (RED)"),
                                     tr("Use road edges to prevent lane departure."), "", this);
  
  // Add all to panel
  addSection(toggle_defs);
  addItem(dlat_mode);
  addItem(lca_gap_toggle);
  addItem(lca_bsm_toggle);
  addItem(soc_toggle);
  addItem(red_toggle);
}
```

### 3.3 Section: Longitudinal Control

```cpp
void EOPPanel::add_longitudinal_section() {
  std::vector<std::tuple<QString, QString, QString>> toggle_defs{
    {
      "",
      QString::fromUtf8("🚗 ") + tr("Longitudinal Control"),
      "",
    },
    {
      "EOPTJAEnabled",
      tr("Traffic Jam Assist (TJA)"),
      tr("Smooth acceleration from standstill in traffic jams."),
    },
    {
      "EOPDLonEnabled",
      tr("Dynamic Longitudinal Profile (DLON)"),
      tr("Automatically switch between Chill and Experimental modes."),
    },
    {
      "EOPMSLCEnabled",
      tr("Map Speed Limit Control (MSLC)"),
      tr("Automatically adjust speed based on posted speed limits."),
    },
  };
  
  // DLON Mode Selector
  std::vector<QString> dlon_modes{tr("Chill"), tr("Auto"), tr("Experimental")};
  dlon_mode = new ButtonParamControl("EOPDLonMode", tr("DLON Mode"),
                                     tr("Chill - Conservative ACC behavior.\n"
                                        "Auto - Automatically switch based on context.\n"
                                        "Experimental - Use end-to-end longitudinal."),
                                     "", dlon_modes);
  
  // MSLC Offset Settings
  auto mslc_offset_pct = new ParamSpinBoxControl("EOPMSLCOffsetPercent",
                                                  tr("MSLC Speed Limit Offset:"),
                                                  tr("Percentage above speed limit.\n0 = Exact limit\n10 = 10% above"),
                                                  "", 0, 20, 1, tr("%"));
  
  auto mslc_offset_fixed = new ParamSpinBoxControl("EOPMSLCOffsetFixed",
                                                   tr("MSLC Fixed Offset:"),
                                                   tr("Fixed km/h above speed limit."),
                                                   "", 0, 20, 1, tr(" km/h"));
  
  // TJA Max Hold
  auto tja_hold = new ParamSpinBoxControl("EOPTJAMaxHoldMinutes",
                                          tr("TJA Max Hold Time:"),
                                          tr("Maximum time to hold at standstill."),
                                          "", 1, 10, 1, tr(" min"));
  
  addSection(toggle_defs);
  addItem(dlon_mode);
  addItem(mslc_offset_pct);
  addItem(mslc_offset_fixed);
  addItem(tja_hold);
}
```

### 3.4 Section: Speed Control

```cpp
void EOPPanel::add_speed_section() {
  std::vector<std::tuple<QString, QString, QString>> toggle_defs{
    {
      "",
      QString::fromUtf8("⚡ ") + tr("Speed Control"),
      "",
    },
    {
      "EOPVTSCEnabled",
      tr("Vision Turn Speed Control (VTSC)"),
      tr("Slow down for curves using vision (0-250m range)."),
    },
    {
      "EOPMTSCEnabled",
      tr("Map Turn Speed Control (MTSC)"),
      tr("Slow down for curves using map data (250-500m range)."),
    },
  };
  
  // TSC Comfort Setting
  auto tsc_comfort = new ParamDoubleSpinBoxControl("EOPTSCTargetLatAccel",
                                                   tr("TSC Comfort Level:"),
                                                   tr("Lower = More conservative (slower in curves).\n"
                                                      "Higher = More aggressive (faster in curves)."),
                                                   "", 1.0, 3.0, 0.1, tr(" m/s²"));
  
  addSection(toggle_defs);
  addItem(tsc_comfort);
}
```

### 3.5 Section: Enhanced Vision (Stereo)

```cpp
void EOPPanel::add_enhanced_section() {
  // Check if stereo hardware available
  bool has_stereo = params.getBool("EOPStereoEnabled");
  
  std::vector<std::tuple<QString, QString, QString>> toggle_defs{
    {
      "",
      QString::fromUtf8("🔮 ") + tr("Enhanced Vision (Stereo Required)"),
      "",
    },
  };
  
  if (!has_stereo) {
    toggle_defs.push_back({
      "",
      tr("Stereo cameras not detected. Enhanced features unavailable."),
      "",
    });
  }
  
  // ELAT Toggle
  auto elat_toggle = new ParamControl("EOPLELATEnabled",
                                      tr("Enhanced Lateral (ELAT)"),
                                      tr("Stereo-based lateral obstacle avoidance."),
                                      "", this);
  elat_toggle->setEnabled(has_stereo);
  
  // ELON Toggle
  auto elon_toggle = new ParamControl("EOPLELONEnabled",
                                      tr("Enhanced Longitudinal (ELON)"),
                                      tr("Stereo-based surface-aware speed control."),
                                      "", this);
  elon_toggle->setEnabled(has_stereo);
  
  // AEB Toggle
  auto aeb_toggle = new ParamControl("EOPAEBEnabled",
                                     tr("Automatic Emergency Braking (AEB)"),
                                     tr("Stereo-based emergency braking (urban only)."),
                                     "", this);
  aeb_toggle->setEnabled(has_stereo);
  
  addSection(toggle_defs);
  addItem(elat_toggle);
  addItem(elon_toggle);
  addItem(aeb_toggle);
}
```

### 3.6 Section: Network & Navigation

```cpp
void EOPPanel::add_network_section() {
  std::vector<std::tuple<QString, QString, QString>> toggle_defs{
    {
      "",
      QString::fromUtf8("🌐 ") + tr("Navigation & Network"),
      "",
    },
    {
      "EOPNavEnabled",
      tr("Enable Navigation (NAVD)"),
      tr("Receive turn-by-turn directions from mobile app."),
    },
    {
      "EOPMapdEnabled",
      tr("Enable Map Data (MAPD)"),
      tr("Download OSM data for curves and speed limits."),
    },
  };
  
  // Navigation Source
  std::vector<QString> nav_sources{tr("None"), tr("HERE"), tr("Mapbox")};
  auto nav_source = new ButtonParamControl("EOPNavSource", tr("Navigation Source"),
                                           tr("Select navigation app on your phone."),
                                           "", nav_sources);
  
  // BLE Settings
  auto ble_toggle = new ParamControl("EOPBluetoothEnabled",
                                     tr("Enable Bluetooth Bridge"),
                                     tr("Allow phone connection via BLE."),
                                     "", this);
  
  addSection(toggle_defs);
  addItem(nav_source);
  addItem(ble_toggle);
}
```

### 3.7 Section: UI Preferences

```cpp
void EOPPanel::add_ui_section() {
  std::vector<std::tuple<QString, QString, QString>> toggle_defs{
    {
      "",
      QString::fromUtf8("🎨 ") + tr("UI Preferences"),
      "",
    },
  };
  
  // Display Mode
  std::vector<QString> display_modes{tr("Standard"), tr("Minimal"), tr("Full")};
  auto display_mode = new ButtonParamControl("EOPUIDisplayMode", tr("Display Mode"),
                                             tr("Standard - Normal display.\n"
                                                "Minimal - Hide non-essential elements.\n"
                                                "Full - Show all metrics."),
                                             "", display_modes);
  
  // Hide HUD Speed
  auto hide_hud = new ParamSpinBoxControl("EOPUIHideHudSpeedKph",
                                          tr("Hide HUD Above Speed:"),
                                          tr("Prevent screen burn-in by hiding HUD at high speeds.\n"
                                             "0 = Never hide"),
                                          "", 0, 200, 10, tr(" km/h"), tr("Never"));
  
  // Brightness
  auto brightness = new ParamSpinBoxControl("EOPUIBrightness",
                                            tr("Screen Brightness:"),
                                            tr("Manual brightness override.\n"
                                               "0 = Auto brightness"),
                                            "", 0, 100, 5, tr("%"), tr("Auto"));
  
  addSection(toggle_defs);
  addItem(display_mode);
  addItem(hide_hud);
  addItem(brightness);
}
```

---

## 4. Visual States

### 4.1 Engagement Indicators

| State | Color | Indicator | Description |
|-------|-------|-----------|-------------|
| **Disengaged** | Gray | ○ | System off |
| **ALCC Only** | Blue | ◐ | Lateral active only |
| **Fully Engaged** | Green | ● | Both lateral + longitudinal |
| **Warning** | Yellow | ▲ | Attention required |
| **Critical** | Red | ✕ | Immediate takeover |

### 4.2 Feature Status Icons

```cpp
// Status bar icons (top of screen)
enum class FeatureIcon {
  VTSC_ACTIVE,    // Curve with arrow
  MTSC_ACTIVE,    // Map with curve
  LCA_ACTIVE,     // Lane change arrows
  MSLC_ACTIVE,    // Speed limit sign
  ELAT_ACTIVE,    // Shield with side waves
  ELON_ACTIVE,    // Road with surface waves
  AEB_STANDBY,    // Brake icon (amber)
  AEB_ACTIVE,     // Brake icon (red)
};
```

---

## 5. On-Road Overlay

### 5.1 Vision Overlays

| Element | Source | Description |
|---------|--------|-------------|
| **Lane Lines** | modelV2 | 4 lane lines (2 per side) |
| **Predicted Path** | modelV2 | E2E path (rainbow color) |
| **Enhanced Path** | pathd | ELAT/ELON adjusted path |
| **Lead Indicator** | modelV2/radar | Green/yellow/red based on distance |
| **Occupancy Grid** | gridd | BEV heat map overlay |
| **Speed Limit** | MSLC | OSM speed limit icon |
| **Curve Warning** | VTSC/MTSC | Upcoming curve indicator |

### 5.2 Alert System

```cpp
enum class EOPAlert {
  // Info (cyan)
  MSLC_SPEED_CHANGE,    // "Speed limit 60 ahead"
  VTSC_CURVE_AHEAD,     // "Curve ahead"
  
  // Warning (yellow)
  LCA_BLINDSPOT,        // "Vehicle in blindspot"
  SOC_OFFSET_ACTIVE,    // "Offsetting for truck"
  
  // Critical (red)
  AEB_BRAKING,          // "Emergency braking!"
  RED_BOUNDARY,         // "Approaching road edge"
};
```

---

## 6. File Structure

```
selfdrive/ui/qt/offroad/
├── eop_panel.cc          # Main panel implementation
├── eop_panel.h           # Header with class definition
├── eop_widgets.cc        # Custom widgets (gauges, icons)
├── eop_widgets.h
└── eop_settings.cc       # Settings persistence

selfdrive/ui/qt/onroad/
├── eop_overlay.cc        # On-road feature indicators
├── eop_alerts.cc         # Alert display system
└── eop_vision.cc         # Vision overlay enhancements
```

---

## 7. Parameter Integration

### 7.1 UI-Relevant Parameters

| Parameter | Type | UI Element | Default |
|-----------|------|------------|---------|
| `EOPUITheme` | String | Theme selector | "Dark" |
| `EOPUIPathColor` | String | Path color picker | "Rainbow" |
| `EOPUILaneWidth` | Int | Lane line width slider | 4 |
| `EOPUIShowGrid` | Bool | Occupancy grid toggle | 0 |
| `EOPUIShowTSC` | Bool | Curve warning toggle | 1 |
| `EOPUIShowMSLC` | Bool | Speed limit icon toggle | 1 |

---

## 8. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Qt5 / GPU Accel | ✅ Done | Mali-G610 optimized |
| EOPPanel Framework | 🏗️ In Progress | Based on dp_panel |
| Feature Toggles | 🏗️ In Progress | All EOP params |
| Visual States | ⚠️ Partial | Basic colors done |
| On-Road Overlays | ⏳ Pending | Enhanced path display |
| Alert System | ⏳ Pending | EOP-specific alerts |

---

## 9. Related Documents

- [EOP OVERVIEW](../OVERVIEW.md) - System architecture
- [NAMING_CONVENTIONS](../NAMING_CONVENTIONS.md) - Parameter naming
- [EOP Panel Code](../../../selfdrive/ui/qt/offroad/eop_panel.cc) - Implementation
