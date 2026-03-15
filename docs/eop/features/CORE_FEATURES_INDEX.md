# EOP Core Vision Features - Implementation Index

> **Document Purpose:** Central index for EOP Core Vision features with implementation priority and complexity analysis.  
> **Last Updated:** 2026-03-15  
> **Reference Forks:** FrogPilot, sunnypilot, dragonpilot

---

## Feature Overview

EOP Core Vision features are **baseline features** available on all RK3588 hardware grades, requiring only the Road/Wide cameras (8mm). They do not require the stereo pipeline or additional NPU compute.

**Hardware Requirements:**
- Road camera (8mm focal): Primary driving camera
- Wide camera (1.7mm focal): Lane detection
- **NO side cameras** - BSM relies on vehicle CAN signals only

---

## Implementation Priority Matrix

Based on research of reference forks (FrogPilot, sunnypilot, dragonpilot) and EOP architecture:

| Priority | Feature | Complexity | Risk | User Impact | Status |
|----------|---------|------------|------|-------------|--------|
| **P1** | [TJA](../controllers/core/TJA.md) | Low | Low | High | 🏗️ Ready |
| **P2** | [VTSC](./core_vision/VTSC.md) | Medium | Low | High | 🏗️ Ready |
| **P3** | [LCA](./core_vision/LCA.md) | Medium | Medium | High | 🏗️ Ready |
| **P4** | [DLAT](./core_vision/DLAT.md) | High | Medium | Medium | 🏗️ Ready |
| **P5** | [DLON](./core_vision/DLON.md) | High | Medium | Medium | 🏗️ Ready |
| **P6** | [MTSC](./core_vision/MTSC.md) | High | Low | Medium | ⏸️ Blocked (MAPD) |
| **P7** | [SOC](./core_vision/SOC.md) | High | High | Low | 🏗️ In Design |
| **P8** | [RED](./core_vision/RED.md) | Very High | High | Medium | 🏗️ In Design |

---

## Feature Details

### P1: TJA (Traffic Jam Assist) 🏗️ READY

**Purpose:** Smooth acceleration from standstill in stop-and-go traffic.

**Why P1?**
- **Simplest implementation** (~15 lines of code)
- **Proven pattern** in all reference forks (FrogPilot, sunnypilot, dragonpilot)
- **High user value** - eliminates jerky acceleration
- **Zero dependencies** - standalone feature

**Implementation:**
- File: `selfdrive/controls/lib/longcontrol.py`
- Toggle: `EOPTJAEnabled`
- Ramp: 0.25 → 1.2 m/s² over 2.0 seconds

**Implementation Time:** 1-2 days

---

### P2: VTSC (Vision Turn Speed Control) 🏗️ READY

**Purpose:** Proactive speed reduction before curves using vision model path prediction.

**Why P2?**
- **Well-documented** in reference forks (FrogPilot's `curve_speed_controller.py`)
- **Established math** - $v = \sqrt{a_{comfort} / \kappa}$
- **User safety** - reduces curve-entry overspeed
- **Single dependency** - only needs `modelV2`

**Implementation:**
- New file: `selfdrive/controls/lib/vtsc.py`
- Toggle: `EOPVTSCEnabled`
- State machine: 5 states (disabled → enabled → entering → turning → leaving)

**Implementation Time:** 3-5 days

---

### P3: LCA (Lane Change Assist) 🏗️ READY

**Purpose:** Nudgeless auto-lane-change with gap evaluation and BSM integration.

**Why P3?**
- **High user value** - eliminates steering nudge requirement
- **Safety focused** - gap evaluation before changing
- **Reference implementations** in FrogPilot and sunnypilot

**Implementation:**
- New file: modifications to `desire_helper.py`
- Toggles: `EOPLCAEnabled`, `EOPLCAGapEvalEnabled`, `EOPLCABSMEnabled`
- State machine: Extended from stock (OFF → PRE_CHANGE → STARTING → FINISHING)

**⚠️ Hardware Limitation:** No side cameras - BSM relies on vehicle CAN only

**Implementation Time:** 5-7 days

---

### P4: DLAT (Dynamic Lateral Profile) 🏗️ READY

**Purpose:** Intelligent switching between Laneful (classical) and Laneless (E2E) lateral control.

**Why P4?**
- **Complex state machine** - requires careful testing
- **User confusion risk** - needs clear UI indicators
- **Depends on modelV2 stability** - may need model updates

**Architecture:**
```
Laneful ←→ Auto (Heuristic) ←→ Laneless
   ↓              ↓               ↓
laneLines    confidence     predictedPath
           thresholding
```

**Implementation Time:** 1-2 weeks

---

### P5: DLON (Dynamic Longitudinal Profile) 🏗️ READY

**Purpose:** Contextual switching between Chill (ACC) and Experimental (E2E) longitudinal control.

**Why P5?**
- **Complex decision logic** - multiple triggers to evaluate
- **Safety critical** - wrong mode = unexpected behavior
- **Depends on DLAT** - may need E2E model readiness

**Key Insight from Research:**
Sunnypilot's DEC is the most sophisticated implementation with:
- Smooth Kalman filters for decision stability
- Mode transition manager with hysteresis
- Emergency override for critical situations

**Implementation Time:** 2-3 weeks

---

### P6: MTSC (Map Turn Speed Control) ⏸️ BLOCKED

**Purpose:** Proactive speed reduction using OpenStreetMap curvature data (250-500m range).

**Why P6?**
- **Depends on MAPD** - needs OSM database
- **GPS dependency** - requires good GPS signal
- **Complements VTSC** - works at longer range

**Architecture:**
```
NAVD (route) → MAPD (OSM lookup) → MTSC (speed calc) → controlsd
                    ↓
              Curvature at
              250-500m ahead
```

**⚠️ BLOCKED:** Cannot proceed until MAPD daemon is implemented

**Implementation Time:** 1 week (after MAPD)

---

### P7: SOC (Smart Offset Controller) 🏗️ IN DESIGN

**Purpose:** Lateral nudge (offset) when passing large vehicles (trucks, buses).

**Why P7?**
- **High complexity** - requires YOLO + stereo fusion
- **Safety risk** - offset could push car into adjacent lane
- **Lower user priority** - "nice to have" vs "essential"

**Implementation Time:** 2-3 weeks

---

### P8: RED (Road Edge Detection) 🏗️ IN DESIGN

**Purpose:** Safety guardrail to prevent laneless mode from crossing road boundaries.

**Why P8?**
- **Highest complexity** - requires vision + depth fusion
- **Safety critical** - false positive = unnecessary intervention
- **Depends on DLAT Laneless** - only needed for E2E lateral

**Key Point:** RED is a Core Vision feature - works with Road camera only; stereo optional

**Implementation Time:** 3-4 weeks

---

## Reference Fork Analysis Summary

### FrogPilot

**Strengths:**
- Most comprehensive feature set
- Well-structured `frogpilot/` namespace
- Extensive user customization
- `CurveSpeedController` - excellent reference for VTSC
- `FrogPilotAcceleration` - good patterns for longitudinal tuning

**Weaknesses:**
- High complexity (500+ parameters)
- Heavy interdependencies
- Difficult to port individual features

**Best For:**
- VTSC/LCA implementation patterns
- Longitudinal control tuning
- UI customization examples

### Sunnypilot

**Strengths:**
- Cleanest architecture
- Excellent documentation
- `dec.py` - best-in-class DLON implementation
- `smart_cruise_control/` - well-modularized VTSC/MTSC
- `nnlc/` - neural network lateral control reference

**Weaknesses:**
- Some features tied to sunnypilot-specific cereal messages

**Best For:**
- DLON/DEC state machine patterns
- VTSC state machine (entering/turning/leaving)
- Code organization patterns

### Dragonpilot

**Strengths:**
- Minimal complexity
- Clean implementations
- Good starting point for basic features

**Weaknesses:**
- Fewer advanced features
- Less documentation

**Best For:**
- Simple feature patterns
- Understanding base openpilot structure

---

## Recommended Implementation Order

### Phase 1: Quick Wins (Weeks 1-3)
1. **TJA** - Quick win, high user value
2. **VTSC** - Build on TJA patterns, establish curve speed foundation
3. **LCA** - Nudgeless lane change

### Phase 2: Core Features (Weeks 4-8)
4. **DLAT** - Enable E2E lateral switching
5. **DLON** - Enable E2E longitudinal switching

### Phase 3: Map Infrastructure (Weeks 9-12)
6. **NAVD** - BLE navigation bridge
7. **MAPD** - OSM integration (CRITICAL PATH)
8. **MTSC** - Requires MAPD completion

### Phase 4: Advanced Features (Weeks 13-18)
9. **SOC** - Advanced lateral feature
10. **RED** - Safety capstone

---

## Common Implementation Patterns

### Pattern 1: Controller in `controls/lib/`

```python
# selfdrive/controls/lib/<feature>.py

class <Feature>:
    def __init__(self, params):
        self.enabled = params.get_bool("EOP<Feature>Enabled")
        
    def update(self, carState, modelV2):
        # Feature logic
        return output
```

### Pattern 2: Integration in `controlsd.py`

```python
# selfdrive/controls/controlsd.py

from openpilot.selfdrive.controls.lib.eop_<feature>_controller import EOP<Feature>

class ControlsD:
    def __init__(self):
        self.eop_<feature> = EOP<Feature>(self.params)
        
    def update(self):
        # Call controller
        feature_output = self.eop_<feature>.update(CS, modelV2)
        # Apply to control
```

---

## Related Documents

- [EOP OVERVIEW](../OVERVIEW.md) - Architecture overview
- [EOP STRATEGY](../STRATEGY.md) - Roadmap and priorities
- [EOP NAMING_CONVENTIONS](../NAMING_CONVENTIONS.md) - Coding standards
- [NEXT_ACTIONS](../NEXT_ACTIONS.md) - Implementation priorities
- [ENHANCED_FEATURES_INDEX.md](./ENHANCED_FEATURES_INDEX.md) - Enhanced Vision features
