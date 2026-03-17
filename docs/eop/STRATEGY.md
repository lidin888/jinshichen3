# EOP Strategic Roadmap & Audit

> **Research Date:** 2026-03-17  
> **Reference Forks Analyzed:** FrogPilot, sunnypilot, dragonpilot  
> **Focus:** Core Vision feature implementation research

---

## 1. Competitive Analysis: Reference Forks

### 1.1 Feature Implementation Comparison

| Feature | FrogPilot | Sunnypilot | Dragonpilot | EOP Strategy |
|---------|-----------|------------|-------------|--------------|
| **TJA** | ✅ `human_acceleration` toggle | ✅ `startAccel` param | ✅ `CP.startAccel` | **Adopt** - Simplest: direct ramp in `longcontrol.py` |
| **VTSC** | ✅ Comprehensive with calibration | ✅ State machine (entering/turning/leaving) | ❌ Not present | **Hybrid** - FrogPilot math + Sunnypilot state machine |
| **DLAT** | ✅ Conditional logic | ✅ `nnlc/` Neural Network LC | ❌ Not present | **Adopt** - Sunnypilot's modular approach |
| **DLON** | ✅ Conditional Experimental | ✅ `dec.py` (388 lines) | ❌ Basic | **Adopt** - Sunnypilot DEC is best-in-class |
| **MTSC** | ✅ Speed limit filler | ✅ `map_controller.py` | ❌ Not present | **Reference** - Sunnypilot implementation |
| **ALCC** | ✅ `AlwaysOnLateral` | ✅ MADS | ✅ Basic | ✅ **EOP Complete** - Reference all three |

### 1.2 Implementation Complexity Analysis

| Feature | Lines of Code* | Dependencies | Risk Level |
|---------|---------------|--------------|------------|
| TJA | ~15 | None | Low |
| VTSC | ~100 | `modelV2` only | Low |
| ALCC | ~50 | `controlsd` | Medium |
| DLAT | ~200 | `modelV2`, lateral planner | Medium |
| DLON | ~400 | `modelV2`, longitudinal MPC | Medium |
| MTSC | ~250 | MAPD, GPS | Low |
| SOC | ~150 | YOLO, stereo | High |
| RED | ~200 | `modelV2`, `gridd` | High |

*Approximate based on reference fork implementations

### 1.3 Key Insights from Research

#### FrogPilot Strengths
- Most comprehensive feature set (500+ parameters)
- `CurveSpeedController` - excellent VTSC reference with calibration
- `FrogPilotAcceleration` - good longitudinal tuning patterns
- Well-structured `frogpilot/` namespace

**Weaknesses:**
- High complexity, heavy interdependencies
- Difficult to port individual features

#### Sunnypilot Strengths
- Cleanest architecture
- `dec.py` - best-in-class DLON implementation with:
  - Smooth Kalman filters for decision stability
  - Mode transition manager with hysteresis
  - Emergency override for critical situations
- `smart_cruise_control/` - well-modularized VTSC/MTSC
- `nnlc/` - neural network lateral control reference

**Weaknesses:**
- Some features tied to SP-specific cereal messages

#### Dragonpilot Strengths
- Minimal complexity
- Clean, simple implementations

**Weaknesses:**
- Fewer advanced features
- Less documentation

---

## 2. EOP Recommended Implementation Roadmap

### Phase 1: Quick Wins (Weeks 1-2)

**Goal:** Deliver high user value with minimal risk

#### P1: TJA (Traffic Jam Assist)
- **Why:** Simplest implementation (~15 lines), proven in all forks
- **Reference:** FrogPilot `longcontrol.py`, sunnypilot `longcontrol.py`
- **Approach:** Fixed 2.0s acceleration ramp (0.25 → 1.2 m/s²)
- **File:** `selfdrive/controls/lib/longcontrol.py`
- **Doc:** [TJA.md](./controllers/core/TJA.md)

#### P2: VTSC (Vision Turn Speed Control)
- **Why:** Well-documented, established math, high safety value
- **Reference:** FrogPilot `curve_speed_controller.py`, sunnypilot `vision_controller.py`
- **Approach:** Hybrid: FrogPilot curvature math + Sunnypilot state machine
- **File:** `selfdrive/controls/lib/vtsc.py`
- **Doc:** [VTSC.md](./controllers/core/VTSC.md)

### Phase 2: Core Intelligence (Weeks 3-6)

**Goal:** Enable E2E capabilities with robust switching logic

#### P3: DLAT (Dynamic Lateral Profile)
- **Why:** Enables E2E lateral when beneficial
- **Reference:** Sunnypilot `nnlc/` directory
- **Approach:** Heuristic probabilistic switcher (Laneful ↔ Laneless)
- **File:** `selfdrive/controls/lib/dlat.py`
- **Doc:** [DLAT.md](./controllers/core/DLAT.md)

#### P4: DLON (Dynamic Longitudinal Profile)
- **Why:** Contextual E2E longitudinal control
- **Reference:** Sunnypilot `dec.py` (primary), FrogPilot CEM (secondary)
- **Approach:** State machine with Kalman-filtered triggers
- **File:** `selfdrive/controls/lib/dlon.py`
- **Doc:** [DLON.md](./controllers/core/DLON.md)

### Phase 3: Navigation Integration (Weeks 7-10)

**Goal:** Proactive planning with map data

#### P5: MAPD + MTSC
- **Why:** Long-range curve awareness
- **Reference:** Sunnypilot `map_controller.py`
- **Dependency:** MAPD OSM database
- **File:** `system/mapd/`, `selfdrive/controls/lib/mtsc.py`
- **Doc:** [MTSC.md](./controllers/core/MTSC.md)

#### P6: NAVD
- **Why:** Navigation bridge from mobile app
- **File:** `system/navd/`

### Phase 4: Advanced Safety (Weeks 11-14)

**Goal:** Advanced safety and comfort features

#### P7: SOC (Smart Offset Controller)
- **Why:** Subjective safety improvement
- **Risk:** Higher - offset could push car into adjacent lane
- **File:** `selfdrive/pathd/soc.py`
- **Doc:** [SOC.md](./controllers/core/SOC.md)

#### P8: RED (Road Edge Detection)
- **Why:** Safety guardrail for Laneless mode
- **Risk:** High - false positive = unnecessary intervention
- **File:** `selfdrive/controls/lib/red.py`
- **Doc:** [RED.md](./controllers/core/RED.md)

---

## 3. Architectural Principles

### 3.1 Keep It Simple (KIS)
- Prefer FrogPilot's complexity level for user features
- Prefer Sunnypilot's architecture for core logic
- Avoid dragonpilot's limitations

### 3.2 Reference Fork Integration Pattern
```
Reference Fork Analysis
        ↓
   Identify Core Pattern
        ↓
   Simplify for EOP
        ↓
   Integrate with EOP Architecture
        ↓
   Document Differences
```

### 3.3 Safety-First Approach
- All features require explicit user toggle (`EOP<Feature>Enabled`)
- Default-off for experimental features
- Conservative tuning initially

---

## 4. Current Status Summary

### Core Controllers - Completed (✅)
- **TJA** - Traffic Jam Assist (`longcontrol.py`)
- **VTSC** - Vision Turn Speed Control (`vtsc.py`)
- **DLAT** - Dynamic Lateral Profile (`dlat.py`)
- **DLON** - Dynamic Longitudinal Profile (`dlon.py`)
- **MTSC** - Map Turn Speed Control (`mtsc.py`)
- **MSLC** - Map Speed Limit Control (`mslc.py`)
- **SOC** - Smart Offset Control (`pathd/soc.py`)
- **RED** - Road Edge Detection (`red.py`)
- **LCA** - Lane Change Assist (`desire_helper.py`)
- **ALCC** - Always Lane Centering (`controlsd.py`)

### Core Daemons - Completed (✅)
- Pipeline architecture (v4l2d, gridd, pathd, modeld)
- MAPD - Map Daemon (`system/mapd/`)
- NAVD - Navigation Daemon (`system/navd/`)
- TRIPD - Trip Statistics (`selfdrive/tripd/`)
- BLE services (ELM327, Telemetry)
- Parameter infrastructure

### Enhanced Controllers - Blocked (⏸️)
- **ELAT** - Requires stereo pipeline completion
- **ELON** - Requires stereo pipeline completion
- **AEB** - Requires safety validation
- **RCD** - Requires SceneSeg integration

---

## 5. Next Actions

### Remaining Work
1. **Unit tests** - Add tests for core controllers
2. **Integration testing** - Field validation
3. **Stereo pipeline** - Complete for enhanced controllers

### Future (v2.0+)
4. **ELAT/ELON** - Enhanced lateral/longitudinal with stereo
5. **AEB** - Autonomous Emergency Braking (requires safety validation)
6. **RCD** - Road Condition Detection

See [IMPLEMENTATION_STATUS.md](./IMPLEMENTATION_STATUS.md) for detailed tracking.

---

## 6. Historical Code Audit Log

### 2026-03-15 - Reference Fork Research

**Research Conducted:**
- Analyzed FrogPilot, sunnypilot, dragonpilot implementations
- Documented feature patterns and complexity
- Created implementation priority matrix
- Designed TJA feature document

**Key Decisions:**
1. **TJA as P1** - Simplest implementation, highest user value
2. **Hybrid approach** - Combine best patterns from multiple forks
3. **Sunnypilot DEC** - Adopt as primary DLON reference
4. **FrogPilot CSC** - Adopt curvature math for VTSC

### Critical Fixes Applied (Previous)
1. **CRITICAL A - pathd.py:** Fixed dead code in collision avoidance alert pipeline.
2. **CRITICAL B - controlsd.py:** Fixed velocity/acceleration unit mismatch in speedAdjustment.
3. **WARNING C - v4l2d.py:** Fixed hardcoded camera paths with dynamic sensor-aware discovery.
4. **STYLE - Daemon Naming:** Unified all daemons to the `CamelCaseD` pattern.
5. **PREFIX - Parameter Strategy:** Standardized on `EOP` prefix for all project extensions.

---

## 7. Related Documents

- [CORE_FEATURES_INDEX.md](./features/CORE_FEATURES_INDEX.md) - Complete feature index
- [OVERVIEW.md](./OVERVIEW.md) - EOP architecture overview
- [NAMING_CONVENTIONS.md](./NAMING_CONVENTIONS.md) - Coding standards
- [NEXT_ACTIONS.md](./NEXT_ACTIONS.md) - Detailed task breakdown

**Reference Forks:**
- [FrogPilot](../../../FrogPilot) - Comprehensive features
- [sunnypilot](../../../sunnypilot) - Clean architecture
- [dragonpilot](../../../dragonpilot) - Minimal complexity
