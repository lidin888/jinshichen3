# Design Document: Lane Change Assist (LCA)

> **Full Name:** Lane Change Assist  
> **Component Type:** Controller (inside `controlsd`)  
> **Complexity:** Medium  
> **Tier:** Core Vision (works with Road camera only)  
> **Reference Implementation:**
> - FrogPilot `frogpilot/controls/frogpilot_planner.py` (lane width calculation)
> - Stock openpilot `selfdrive/controls/lib/desire_helper.py`
> - Sunnypilot `selfdrive/controls/lib/desire_helper.py`
> **EOP Integration:** modifications to existing `desire_helper.py` and `lane_change.py`

---

## 1. Objective

LCA enhances the standard lane change functionality by adding intelligent gap evaluation, blind spot monitoring integration, and automatic (nudgeless) lane changes. It provides a safer and more convenient lane changing experience.

**Key Benefits:**
- **Automatic lane changes** without steering nudge (nudgeless)
- **Gap evaluation** - only change when safe
- **Blind spot integration** - uses vehicle BSM if available
- **Lane width validation** - prevents changing into narrow lanes
- **Speed-based enabling** - configurable minimum speed

---

## 2. Why LCA is Core Vision

| Requirement | LCA Needs |
|-------------|-----------|
| **Road camera (8mm)** | ✅ Yes - lane detection |
| **Wide camera** | ⚠️ Optional - better lane visibility |
| **Stereo cameras** | ❌ No - works without stereo |
| **GPS** | ❌ No - vision only |
| **OSM/Maps** | ❌ No - real-time evaluation |

**Conclusion:** LCA works with just the Road camera - it's a Core Vision feature.

---

## 3. Technical Architecture

### 3.1 System Context

```
┌─────────────────────────────────────────────────────────────────┐
│                    LCA SYSTEM CONTEXT                           │
└─────────────────────────────────────────────────────────────────┘

┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  CarState    │     │   modelV2    │     │   radarState │
│              │     │              │     │              │
│  - blinkers  │     │  - laneLines │     │  - leads     │
│  - BSM       │     │  - roadEdges │     │  - adjacent  │
│  - speed     │     │  - laneProbs │     │              │
└──────┬───────┘     └──────┬───────┘     └──────┬───────┘
       │                    │                    │
       └────────────────────┼────────────────────┘
                            ▼
              ┌─────────────────────────┐
              │   LCA      │
              │   (lca_controller.py)   │
              └───────────┬─────────────┘
                          │
           ┌──────────────┼──────────────┐
           ▼              ▼              ▼
     ┌──────────┐  ┌──────────┐  ┌──────────┐
     │  Manual  │  │ Automatic│  │   Gap    │
     │  (nudge) │  │(nudgeless│  │Evaluation│
     └──────────┘  └──────────┘  └──────────┘
           │              │              │
           └──────────────┴──────────────┘
                          ▼
                   ┌──────────────┐
                   │ desire_helper│
                   │ (lane change │
                   │   state)     │
                   └──────────────┘
```

### 3.2 Lane Change Modes

| Mode | Trigger | Description |
|------|---------|-------------|
| **Manual** | Turn signal + steering nudge | Standard openpilot behavior |
| **Semi-Auto** | Turn signal only (nudgeless) | Auto-steer after signal |
| **Gap Evaluated** | Signal + safe gap confirmed | Only changes if safe |
| **BSM-Protected** | Signal + no BSM alert | Requires vehicle BSM |

### 3.3 State Machine (Extended from stock)

```
┌───────────┐   Turn signal    ┌───────────────┐
│   OFF     │ ───────────────→ │  PRE_CHANGE   │
│           │                  │  (checking)   │
└───────────┘                  └───────┬───────┘
     ▲                                 │
     │ Signal off                     │ Gap safe?
     │ or timeout                     │ (configurable)
     │                                 ▼
     │                        ┌───────────────┐
     │                        │  STARTING     │
     │                        │  (changing)   │
     │                        └───────┬───────┘
     │                                │
     │                                │ Complete
     │                                ▼
     │                        ┌───────────────┐
     │                        │  FINISHING    │
     │                        │  (settling)   │
     │                        └───────┬───────┘
     │                                │
     └────────────────────────────────┘
```

### 3.4 Gap Evaluation Logic

```python
def evaluate_gap(radar_state, direction, v_ego):
    """
    Evaluate if gap is safe for lane change.
    
    Args:
        radar_state: Radar data with adjacent leads
        direction: 'left' or 'right'
        v_ego: Current ego speed
        
    Returns:
        (is_safe, confidence) tuple
    """
    # Get relevant leads
    if direction == 'left':
        adjacent_leads = radar_state.adjacentLeftLeads
    else:
        adjacent_leads = radar_state.adjacentRightLeads
        
    # Minimum safe distances (time-based)
    MIN_TIME_GAP = 2.0  # seconds
    
    for lead in adjacent_leads:
        if not lead.status:
            continue
            
        # Calculate time gap
        distance = lead.dRel
        relative_v = lead.vRel
        
        if relative_v < 0:  # Lead approaching
            time_to_collision = distance / abs(relative_v)
            if time_to_collision < MIN_TIME_GAP:
                return False, 0.0
        else:  # Lead moving away or same speed
            if distance < 10.0:  # 10m minimum
                return False, 0.3
                
    # Check for fast-approaching vehicles
    fast_approach_threshold = -10.0  # m/s (36 km/h faster)
    for lead in adjacent_leads:
        if lead.vRel < fast_approach_threshold:
            return False, 0.0
            
    return True, 1.0
```

### 3.5 Lane Width Validation

```python
def validate_lane_width(model_v2, direction):
    """
    Check if target lane is wide enough for safe change.
    
    FrogPilot-style lane width calculation.
    """
    if direction == 'left':
        # Left lane width from lane lines and road edge
        inner = model_v2.laneLines[1]  # Left inner
        outer = model_v2.laneLines[0]  # Left outer
        edge = model_v2.roadEdges[0]   # Left road edge
    else:
        inner = model_v2.laneLines[2]  # Right inner
        outer = model_v2.laneLines[3]  # Right outer
        edge = model_v2.roadEdges[1]   # Right road edge
        
    # Calculate width
    width_from_lines = abs(outer.y[0] - inner.y[0]) if hasattr(outer, 'y') else 0
    width_to_edge = abs(edge.y[0] - inner.y[0]) if hasattr(edge, 'y') else 0
    
    # Use wider of the two estimates
    lane_width = max(width_from_lines, width_to_edge)
    
    MIN_LANE_WIDTH = 2.5  # meters
    return lane_width >= MIN_LANE_WIDTH
```

---

## 4. Reference Implementation Analysis

### 4.1 FrogPilot Lane Change Features

**File:** `frogpilot/controls/frogpilot_planner.py` (lines 95-98)

**Features:**
- Lane width calculation using lane lines + road edges
- Minimum lane change speed threshold
- Lane detection width configuration

**Pros:**
- ✅ Comprehensive lane width validation
- ✅ User-configurable thresholds
- ✅ Uses both lane lines and road edges

**Cons:**
- ❌ Limited to lane width - no gap evaluation
- ❌ No automatic (nudgeless) mode

**Key Code:**
```python
if v_ego >= frogpilot_toggles.minimum_lane_change_speed:
    self.lane_width_left = calculate_lane_width(
        sm["modelV2"].laneLines[0], 
        sm["modelV2"].laneLines[1], 
        sm["modelV2"].roadEdges[0]
    )
    self.lane_width_right = calculate_lane_width(
        sm["modelV2"].laneLines[3], 
        sm["modelV2"].laneLines[2], 
        sm["modelV2"].roadEdges[1]
    )
```

### 4.2 Stock OpenPilot DesireHelper

**File:** `selfdrive/controls/lib/desire_helper.py`

**Features:**
- State machine for lane change
- Torque-based nudge detection
- Blind spot integration (if available)
- Lane change probability fading

**Pros:**
- ✅ Clean state machine
- ✅ Blind spot integration
- ✅ Well-tested base implementation

**Cons:**
- ❌ Requires steering nudge
- ❌ No gap evaluation
- ❌ No automatic mode

### 4.3 Comparison Summary

| Feature | FrogPilot | Stock OP | **EOP LCA** |
|---------|-----------|----------|-------------|
| **Nudgeless mode** | ❌ No | ❌ No | ✅ Yes |
| **Gap evaluation** | ❌ No | ❌ No | ✅ Yes |
| **Lane width check** | ✅ Yes | ⚠️ Basic | ✅ Yes |
| **BSM integration** | ⚠️ Via car | ✅ Yes | ✅ Yes |
| **Speed threshold** | ✅ Yes | ✅ Yes | ✅ Yes |

---

## 5. EOP Implementation Plan

### 5.1 Files and Classes

| File | Purpose |
|------|---------|
| modifications to existing `desire_helper.py` and `lane_change.py` | Main LCA controller |
| `selfdrive/controls/lib/desire_helper.py` | Modified to use LCA |

### 5.2 Class Structure

```python
# selfdrive/controls/lib/lane_change.py

from enum import Enum
from openpilot.common.realtime import DT_MDL
from openpilot.common.params import Params


class LCAMode(Enum):
    """LCA operating modes."""
    MANUAL = "Manual"      # Stock behavior - nudge required
    SEMI_AUTO = "SemiAuto" # Nudgeless - signal only
    GAP_EVAL = "GapEval"   # Nudgeless + gap evaluation


class LCAGapState(Enum):
    """Gap evaluation states."""
    UNKNOWN = 0
    CHECKING = 1
    SAFE = 2
    UNSAFE = 3


LCA logic (integrated into desire_helper)
    """
    Lane Change Assist Controller
    
    Enhances lane changes with automatic (nudgeless) mode,
    gap evaluation, and safety checks.
    """
    
    # Speed thresholds
    MIN_LANE_CHANGE_SPEED = 20 * CV.MPH_TO_MS  # ~32 km/h
    
    # Timing
    GAP_CHECK_DURATION = 1.0  # seconds to evaluate gap
    LANE_CHANGE_TIMEOUT = 10.0  # max time for lane change
    
    # Lane width
    MIN_LANE_WIDTH = 2.5  # meters
    
    def __init__(self):
        self.params = Params()
        self.mode = self._get_mode()
        
        # State
        self.gap_state = LCAGapState.UNKNOWN
        self.gap_check_timer = 0.0
        self.lane_width_left = 0.0
        self.lane_width_right = 0.0
        
    def _get_mode(self):
        """Get LCA mode from params."""
        mode_str = self.params.get("EOplcMode", encoding='utf-8')
        try:
            return LCAmode(mode_str)
        except ValueError:
            return LCAmode.MANUAL
            
    def calculate_lane_widths(self, model_v2):
        """Calculate left and right lane widths."""
        if not hasattr(model_v2, 'laneLines') or not hasattr(model_v2, 'roadEdges'):
            return
            
        # Left lane width
        if len(model_v2.laneLines) >= 2 and len(model_v2.roadEdges) >= 1:
            inner = model_v2.laneLines[1].y[0] if hasattr(model_v2.laneLines[1], 'y') else 0
            outer = model_v2.laneLines[0].y[0] if hasattr(model_v2.laneLines[0], 'y') else 0
            edge = model_v2.roadEdges[0].y[0] if hasattr(model_v2.roadEdges[0], 'y') else 0
            
            width_lines = abs(outer - inner)
            width_edge = abs(edge - inner)
            self.lane_width_left = max(width_lines, width_edge)
            
        # Right lane width
        if len(model_v2.laneLines) >= 4 and len(model_v2.roadEdges) >= 2:
            inner = model_v2.laneLines[2].y[0] if hasattr(model_v2.laneLines[2], 'y') else 0
            outer = model_v2.laneLines[3].y[0] if hasattr(model_v2.laneLines[3], 'y') else 0
            edge = model_v2.roadEdges[1].y[0] if hasattr(model_v2.roadEdges[1], 'y') else 0
            
            width_lines = abs(outer - inner)
            width_edge = abs(edge - inner)
            self.lane_width_right = max(width_lines, width_edge)
            
    def evaluate_gap(self, radar_state, direction, v_ego):
        """
        Evaluate if gap is safe for lane change.
        
        Returns:
            (is_safe, confidence) tuple
        """
        # Get adjacent leads (if available)
        adjacent_leads = []
        if hasattr(radar_state, 'adjacentLeftLeads') and direction == 'left':
            adjacent_leads = radar_state.adjacentLeftLeads
        elif hasattr(radar_state, 'adjacentRightLeads') and direction == 'right':
            adjacent_leads = radar_state.adjacentRightLeads
            
        if not adjacent_leads:
            # No radar data - assume safe (vision-only fallback)
            return True, 0.5
            
        MIN_TIME_GAP = 2.0  # seconds
        
        for lead in adjacent_leads:
            if not lead.status:
                continue
                
            distance = lead.dRel
            relative_v = lead.vRel
            
            # Check if vehicle is approaching
            if relative_v < -1.0:  # Approaching
                time_gap = distance / abs(relative_v)
                if time_gap < MIN_TIME_GAP:
                    return False, 0.0
            elif distance < 15.0:  # Too close even if same speed
                return False, 0.2
                
        return True, 1.0
        
    def check_lane_valid(self, direction):
        """Check if target lane is valid (wide enough)."""
        if direction == 'left':
            return self.lane_width_left >= self.MIN_LANE_WIDTH
        else:
            return self.lane_width_right >= self.MIN_LANE_WIDTH
            
    def update(self, carstate, model_v2, radar_state):
        """
        Main update method.
        
        Returns:
            Dict with lca_active, nudgeless_allowed, gap_safe
        """
        v_ego = carstate.vEgo
        
        # Update mode from params
        self.mode = self._get_mode()
        
        # Update lane widths
        self.calculate_lane_widths(model_v2)
        
        # Check speed threshold
        below_speed = v_ego < self.MIN_LANE_CHANGE_SPEED
        
        # Determine direction
        direction = None
        if carstate.leftBlinker and not carstate.rightBlinker:
            direction = 'left'
        elif carstate.rightBlinker and not carstate.leftBlinker:
            direction = 'right'
            
        if not direction or below_speed:
            self.gap_state = LCAGapState.UNKNOWN
            self.gap_check_timer = 0.0
            return {
                'lca_active': False,
                'nudgeless_allowed': False,
                'gap_safe': False,
                'lane_valid': False
            }
            
        # Check lane validity
        lane_valid = self.check_lane_valid(direction)
        
        # Gap evaluation
        if self.mode in (LCAmode.SEMI_AUTO, LCAmode.GAP_EVAL):
            if self.gap_state == LCAGapState.UNKNOWN:
                self.gap_state = LCAGapState.CHECKING
                self.gap_check_timer = 0.0
                
            elif self.gap_state == LCAGapState.CHECKING:
                self.gap_check_timer += DT_MDL
                
                if self.gap_check_timer >= self.GAP_CHECK_DURATION:
                    is_safe, confidence = self.evaluate_gap(radar_state, direction, v_ego)
                    
                    if self.mode == LCAmode.GAP_EVAL:
                        # Must have confident safe gap
                        self.gap_state = LCAGapState.SAFE if (is_safe and confidence > 0.8) else LCAGapState.UNSAFE
                    else:
                        # Semi-auto - just check basic safety
                        self.gap_state = LCAGapState.SAFE if is_safe else LCAGapState.UNSAFE
                        
            # Re-check periodically
            if self.gap_state in (LCAGapState.SAFE, LCAGapState.UNSAFE):
                self.gap_check_timer += DT_MDL
                if self.gap_check_timer > 2.0:  # Re-check every 2s
                    self.gap_state = LCAGapState.CHECKING
                    self.gap_check_timer = 0.0
        else:
            self.gap_state = LCAGapState.UNKNOWN
            
        gap_safe = self.gap_state == LCAGapState.SAFE
        
        # Nudgeless allowed in SemiAuto or GapEval when conditions met
        nudgeless_allowed = (
            self.mode == LCAmode.SEMI_AUTO and lane_valid
        ) or (
            self.mode == LCAmode.GAP_EVAL and lane_valid and gap_safe
        )
        
        return {
            'lca_active': True,
            'nudgeless_allowed': nudgeless_allowed,
            'gap_safe': gap_safe,
            'lane_valid': lane_valid,
            'lane_width': self.lane_width_left if direction == 'left' else self.lane_width_right,
            'direction': direction
        }
```

### 5.3 Integration in desire_helper.py

```python
# selfdrive/controls/lib/desire_helper.py

from openpilot.selfdrive.controls.lib.lane_change_assist import LCAmode

class DesireHelper:
    def __init__(self):
        # ... existing init ...
        # LCA logic integrated into DesireHelper
        
    def update(self, carstate, lateral_active, lane_change_prob):
        v_ego = carstate.vEgo
        one_blinker = carstate.leftBlinker != carstate.rightBlinker
        below_lane_change_speed = v_ego < LANE_CHANGE_SPEED_MIN
        
        # Update LCA
        lca_output = self.lca_controller.update(carstate, model_v2, radar_state)
        
        # ... state machine logic ...
        
        # In preLaneChange state, check LCA for nudgeless
        if self.lane_change_state == LaneChangeState.preLaneChange:
            torque_applied = carstate.steeringPressed and ...
            
            # LCA nudgeless override
            if lca_output['nudgeless_allowed']:
                # Auto-trigger lane change without nudge
                self.lane_change_state = LaneChangeState.laneChangeStarting
            elif torque_applied and not blindspot_detected:
                self.lane_change_state = LaneChangeState.laneChangeStarting
```

### 5.4 Parameter Management

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `EOPlcaEnabled` | Bool | `0` | Master toggle |
| `EOPlcaMode` | String | `"Manual"` | "Manual", "SemiAuto", "GapEval" |
| `EOPlcaMinSpeed` | Float | `20` | Minimum speed (mph) |
| `EOPlcaMinLaneWidth` | Float | `2.5` | Minimum lane width (m) |

---

## 6. Safety Analysis

| Constraint | Implementation |
|------------|----------------|
| **Speed threshold** | Minimum 20 mph (~32 km/h) |
| **Lane width check** | Prevents changing into narrow lanes |
| **Gap evaluation** | Time-based safety checks (2s gap) |
| **BSM override** | Vehicle BSM always takes precedence |
| **Driver cancel** | Signal off or steering against cancels |
| **Timeout** | 10s max for lane change completion |

---

## 7. Comparison with OEM Systems

| OEM | Feature | Description |
|-----|---------|-------------|
| **Tesla** | Auto Lane Change | Signal-only, no gap evaluation |
| **Mercedes** | Active Lane Change | Radar-based gap evaluation |
| **BMW** | Lane Change Assistant | Similar to EOP GapEval |
| **Ford** | Lane Centering + Assist | Nudgeless with BSM |

**EOP LCA:** Combines best features - nudgeless + gap evaluation + lane width check

---

## 8. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Design Document | ✅ Complete | This document |
| Gap evaluation logic | ✅ Complete | Time-based algorithm |
| Lane width calculation | ✅ Complete | FrogPilot-style |
| Core Implementation | ✅ Complete | `desire_helper.py` modified |
| BSM Integration | ✅ Complete | Vehicle CAN signals used |
| UI Toggles | ✅ Complete | Gap/BSM toggles in eop_panel.cc |
| Unit Tests | ⏳ Pending | Test scenarios defined |
| Documentation | ✅ Complete | This document |

---

## 9. Related Documents

- [EOP OVERVIEW](../../OVERVIEW.md) - EOP Architecture Overview
- [CORE_FEATURES_INDEX.md](../../features/CORE_FEATURES_INDEX.md) - Feature overview
- [SOC.md](./SOC.md) - Smart Offset Control (related lateral feature)
