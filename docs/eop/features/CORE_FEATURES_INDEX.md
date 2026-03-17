# EOP Core Vision Features - Implementation Index

> **Document Purpose:** Central index for EOP Core Vision features with implementation priority and complexity analysis.
> **Last Updated:** 2026-03-17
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
| **P0** | [ALCC](../controllers/core/ALCC.md) | Low | Low | Very High | ✅ Complete |
| **P1** | [TJA](../controllers/core/TJA.md) | Low | Low | High | ✅ Complete |
| **P2** | [VTSC](../controllers/core/VTSC.md) | Medium | Low | High | ✅ Complete |
| **P3** | [LCA](../controllers/core/LCA.md) | Medium | Medium | High | ✅ Complete |
| **P4** | [DLAT](../controllers/core/DLAT.md) | High | Medium | Medium | ✅ Complete |
| **P5** | [DLON](../controllers/core/DLON.md) | High | Medium | Medium | ✅ Complete |
| **P6** | [MTSC](../controllers/core/MTSC.md) | High | Low | Medium | ✅ Complete |
| **P6** | [MSLC](../controllers/core/MSLC.md) | Medium | Low | Medium | ✅ Complete |
| **P7** | [SOC](../controllers/core/SOC.md) | High | High | Low | ✅ Complete |
| **P8** | [RED](../controllers/core/RED.md) | Very High | High | Medium | ✅ Complete |

**All 10 Core Controllers are now implemented.** See [IMPLEMENTATION_STATUS.md](../IMPLEMENTATION_STATUS.md) for details.

---

## Feature Details

### P0: ALCC (Always Lane Centering Control) ✅ COMPLETE

**Purpose:** Continuous lateral assistance independently of main engagement state.

**Why P0?**
- **Highest user value** - lateral control always available
- **Foundation feature** - enables all other lateral features
- **Reference implementations** in FrogPilot (AlwaysOnLateral), sunnypilot (MADS)

**Implementation:**
- File: `selfdrive/controls/controlsd.py` (lines 126-148)
- Toggles: `EOPLatALCC`, `EOPALCCAllowAlways`, `EOPALCCHoldAtStandstill`
- Soft override: Torque-based pausing (1.0 Nm threshold)

**Status:** Fully integrated with visual feedback (blue wheel)

---

### P1: TJA (Traffic Jam Assist) ✅ COMPLETE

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

**Status:** Implemented and integrated

---

### P2: VTSC (Vision Turn Speed Control) ✅ COMPLETE

**Purpose:** Proactive speed reduction before curves using vision model path prediction.

**Why P2?**
- **Well-documented** in reference forks (FrogPilot's `curve_speed_controller.py`)
- **Established math** - $v = \sqrt{a_{comfort} / \kappa}$
- **User safety** - reduces curve-entry overspeed
- **Single dependency** - only needs `modelV2`

**Implementation:**
- File: `selfdrive/controls/lib/vtsc.py`
- Toggle: `EOPVTSCEnabled`
- State machine: 5 states (disabled → enabled → entering → turning → leaving)

**Status:** Implemented with longitudinal_planner.py integration

---

### P3: LCA (Lane Change Assist) ✅ COMPLETE

**Purpose:** Nudgeless auto-lane-change with gap evaluation and BSM integration.

**Why P3?**
- **High user value** - eliminates steering nudge requirement
- **Safety focused** - gap evaluation before changing
- **Reference implementations** in FrogPilot and sunnypilot

**Implementation:**
- File: `selfdrive/controls/lib/desire_helper.py` (modified)
- Toggles: `EOPLCAEnabled`, `EOPLCAGapEvalEnabled`, `EOPLCABSMEnabled`
- State machine: Extended from stock (OFF → PRE_CHANGE → STARTING → FINISHING)

**Note:** BSM relies on vehicle CAN signals (leftBlindspot, rightBlindspot)

**Status:** Implemented with UI toggles for gap eval and BSM

---

### P4: DLAT (Dynamic Lateral Profile) ✅ COMPLETE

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

**Implementation:**
- File: `selfdrive/controls/lib/dlat.py`
- Toggle: `EOPDLATMode` (Laneful/Auto/Laneless)
- 3-state hysteresis for stable transitions

**Status:** Implemented with controlsd.py integration

---

### P5: DLON (Dynamic Longitudinal Profile) ✅ COMPLETE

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

**Implementation:**
- File: `selfdrive/controls/lib/dlon.py`
- Toggle: `EOPDLONMode` (Chill/Auto/Experimental)
- Kalman-filtered trigger evaluation

**Status:** Implemented with longitudinal_planner.py integration

---

### P6: MTSC (Map Turn Speed Control) ✅ COMPLETE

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

**Implementation:**
- File: `selfdrive/controls/lib/mtsc.py`
- Toggle: `EOPMTSCEnabled`
- Curvature queries via MAPD

**Status:** Implemented with MAPD integration complete

---

### P6: MSLC (Map Speed Limit Control) ✅ COMPLETE

**Purpose:** Automatic cruise speed adjustment based on OSM speed limits.

**Why P6?**
- **Companion to MTSC** - shares MAPD infrastructure
- **User convenience** - auto speed limit following
- **Configurable offsets** - percent or fixed km/h above limit

**Implementation:**
- File: `selfdrive/controls/lib/mslc.py`
- Toggles: `EOPMSLCEnabled`, `EOPMSLCOffsetPercent`, `EOPMSLCOffsetFixed`
- Speed limit queries via MAPD

**Status:** Implemented with UI offset controls

---

### P7: SOC (Smart Offset Controller) ✅ COMPLETE

**Purpose:** Lateral nudge (offset) when fast-closing objects are ahead.

**Why P7?**
- **High complexity** - requires object tracking
- **Safety risk** - offset could push car into adjacent lane
- **Lower user priority** - "nice to have" vs "essential"

**Implementation:**
- File: `selfdrive/pathd/soc.py`
- Toggle: `EOPSOCEnabled`
- Algorithm: Closing-speed based (evolved from vehicle-type design)

**Status:** Implemented with PathD trajectory integration

---

### P8: RED (Road Edge Detection) ✅ COMPLETE

**Purpose:** Safety guardrail to prevent laneless mode from crossing road boundaries.

**Why P8?**
- **Highest complexity** - requires vision + depth fusion
- **Safety critical** - false positive = unnecessary intervention
- **Depends on DLAT Laneless** - only needed for E2E lateral

**Key Point:** RED is a Core Vision feature - works with Road camera only; stereo optional

**Implementation:**
- File: `selfdrive/controls/lib/red.py`
- Toggle: `EOPREDEnabled`
- Multi-sensor fusion: Vision (0.5) + YOLO (0.3) + Stereo (0.2)
- 4-state machine: INACTIVE → MONITORING → WARNING → CRITICAL

**Status:** Implemented with controlsd.py curvature adjustment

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

## Implementation Summary

### ✅ All Core Features Complete (2026-03-17)

| Phase | Features | Status |
|-------|----------|--------|
| **Phase 1** | TJA, VTSC, LCA | ✅ Complete |
| **Phase 2** | DLAT, DLON | ✅ Complete |
| **Phase 3** | NAVD, MAPD, MTSC, MSLC | ✅ Complete |
| **Phase 4** | SOC, RED | ✅ Complete |

### Next Steps
- Unit tests for all controllers
- Field validation and tuning
- Enhanced controllers (ELAT, ELON, AEB) in Phase 2+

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
- [RTK_IMPACT_ON_MAPD_NAVD.md](./RTK_IMPACT_ON_MAPD_NAVD.md) - RTK GPS impact on map/navigation
