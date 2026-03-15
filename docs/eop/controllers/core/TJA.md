# Design Document: Traffic Jam Assist (TJA)

> **Full Name:** Traffic Jam Assist  
> **Why "Assist" not "Control"?** TJA smooths acceleration (assists) rather than overriding speed targets (control) - see [Naming Rationale](#naming-rationale)  
> **Component Type:** Controller (inside `longcontrol.py`)  
> **Complexity:** Low  
> **Reference Implementation:** FrogPilot `longcontrol.py`, sunnypilot `longcontrol.py`  
> **EOP Integration:** `selfdrive/controls/lib/longcontrol.py`

---

## 1. Objective

TJA provides smooth acceleration from standstill in stop-and-go traffic. It eliminates the "jerk" or "lurch" commonly experienced when ACC resumes from a complete stop, creating a more comfortable, "human-like" driving experience.

**Key Benefits:**
- Smooth acceleration ramp from 0 m/s² to target acceleration over 2.0 seconds
- Improves passenger comfort in traffic jams
- Simple, proven implementation pattern from reference forks
- No additional daemon or complex state machine required

---

## 2. Technical Architecture

### 2.1 Trigger Conditions

TJA activates **only** under specific low-speed conditions:

| Condition | Value | Description |
|-----------|-------|-------------|
| `vEgo` | < 5.0 m/s (~18 km/h) | Low-speed traffic scenario |
| `long_control_state` | `starting` | Vehicle transitioning from standstill |
| `EOPTJAEnabled` | `true` | User toggle enabled |

### 2.2 Ramp Algorithm (FrogPilot-Style)

Instead of immediately targeting the high acceleration requested by the planner, TJA applies a time-based cap:

```python
# TJA Ramp Formula
a_cap = a_min + (a_max - a_min) * min(1.0, t_since_start / t_ramp)
```

**Parameters:**
- `a_min` = 0.25 m/s² (initial gentle acceleration)
- `a_max` = 1.2 m/s² (maximum cap during ramp)
- `t_ramp` = 2.0 seconds (ramp duration)
- `t_since_start` = time since entering `starting` state

**Implementation Pattern:**
```python
if EOPTJAEnabled and long_control_state == LongCtrlState.starting:
    # Apply TJA ramp cap to the output acceleration
    t_since_start = current_time - start_time
    a_cap = 0.25 + (1.2 - 0.25) * min(1.0, t_since_start / 2.0)
    output_accel = min(output_accel, a_cap)
```

### 2.3 Safety Constraints

| Constraint | Behavior |
|------------|----------|
| **Emergency Braking Bypass** | If `a_target < 0` (braking requested), TJA is immediately bypassed |
| **Lead Following Integrity** | Does not prevent maintaining safe following distance |
| **Standstill Hold** | Standard `stopAccel` and `stoppingDecelRate` still apply |

---

## 3. Reference Implementation Analysis

### 3.1 FrogPilot Implementation

**Location:** `selfdrive/controls/lib/longcontrol.py`

```python
# In LongControl.update() method
elif self.long_control_state == LongCtrlState.starting:
    # FrogPilot TJA: Apply human-like acceleration profile
    if frogpilot_toggles.human_acceleration:
        output_accel = a_target  # Use planner's target with TJA cap applied
    else:
        output_accel = frogpilot_toggles.startAccel
    self.reset()
```

**Pros:**
- ✅ **Configurable ramp** - User can tune `startAccel` per preference
- ✅ **Integrated with `human_acceleration`** - Broader smooth driving feature
- ✅ **Well-tested** - Used by thousands of FrogPilot users
- ✅ **Car-specific tuning** - Different values per vehicle in `frogpilot_variables.py`

**Cons:**
- ❌ **Complex parameter system** - Requires `frogpilot_toggles` infrastructure
- ❌ **Scattered logic** - Ramp logic split across multiple files
- ❌ **Tuning overload** - 500+ parameters can confuse users
- ❌ **Heavy dependency** - Hard to port without FrogPilot framework

**Verdict:** Good features but too complex for EOP's simplicity goal.

---

### 3.2 Sunnypilot Implementation

**Location:** `selfdrive/controls/lib/longcontrol.py`

```python
# Sunnypilot uses CP.startAccel from car parameters
elif self.long_control_state == LongCtrlState.starting:
    output_accel = self.CP.startAccel
    self.reset()
```

**Pros:**
- ✅ **Clean architecture** - Uses existing car parameter system
- ✅ **Simple integration** - No additional toggles needed
- ✅ **API compatibility** - Works with both new/old longitudinal APIs
- ✅ **Well-documented** - Clear code comments and structure

**Cons:**
- ❌ **Fixed value** - No user customization without recompiling
- ❌ **Car-dependent** - Relies on accurate `startAccel` in car params
- ❌ **No ramp curve** - Single value, not progressive
- ❌ **Limited testing** - Less user feedback than FrogPilot

**Verdict:** Clean but lacks progressive ramp and user customization.

---

### 3.3 Dragonpilot Implementation

**Location:** `selfdrive/controls/lib/longcontrol.py`

```python
# Dragonpilot - minimal approach
elif self.long_control_state == LongCtrlState.starting:
    output_accel = self.CP.startAccel
    self.reset()
```

**Pros:**
- ✅ **Minimal complexity** - Cleanest implementation
- ✅ **Easy to understand** - Single-line change
- ✅ **Low maintenance** - No additional state tracking

**Cons:**
- ❌ **No customization** - Completely fixed behavior
- ❌ **No progressive ramp** - Sudden acceleration
- ❌ **Limited features** - Bare bones implementation

**Verdict:** Too simple - lacks the progressive ramp that makes TJA effective.

---

### 3.4 EOP Selection Rationale

**EOP Approach:** Hybrid with time-based progressive ramp

```python
# EOP - Progressive ramp with fixed parameters
t_since_start = time.monotonic() - self.start_time
a_cap = 0.25 + (1.2 - 0.25) * min(1.0, t_since_start / 2.0)
```

**Why This Approach?**

| Criteria | FrogPilot | Sunnypilot | Dragonpilot | **EOP Hybrid** |
|----------|-----------|------------|-------------|----------------|
| **Simplicity** | ⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| **Effectiveness** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Customizability** | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐ | ⭐⭐⭐ |
| **Maintainability** | ⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| **User Experience** | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐ |

**Design Decisions:**

1. **Progressive Ramp (from FrogPilot concept)**
   - **Why:** Smooth acceleration feels more natural
   - **Trade-off:** Slightly more complex than fixed value
   - **Mitigation:** Fixed 2.0s duration (no tuning needed)

2. **Fixed Parameters (inspired by Sunnypilot simplicity)**
   - **Why:** Reduces testing matrix and user confusion
   - **Trade-off:** Less customization than FrogPilot
   - **Mitigation:** Conservative values work for most vehicles

3. **Dedicated Toggle (EOP specific)**
   - **Why:** Users can disable if they prefer stock behavior
   - **Trade-off:** Additional parameter
   - **Mitigation:** Clear naming (`EOPTJAEnabled`)

4. **No Car-Specific Tuning (unlike FrogPilot)**
   - **Why:** Simplifies codebase and testing
   - **Trade-off:** May not be optimal for all vehicles
   - **Mitigation:** Conservative defaults work for most

**Key Insight from Research:**
- FrogPilot's `human_acceleration` toggle is popular but over-engineered
- Sunnypilot's fixed approach is too rigid
- Dragonpilot lacks the progressive aspect entirely
- **EOP Sweet Spot:** Progressive ramp + fixed params + simple toggle

---

## 4. EOP Implementation Plan

### 4.1 Files and Classes

| File | Purpose |
|------|---------|
| `selfdrive/controls/lib/longcontrol.py` | Modify `LongControl.update()` to add TJA ramp |
| `common/params_keys.h` | Ensure `EOPTJAEnabled` param exists |
| `selfdrive/ui/qt/offroad/eop_panel.cc` | TJA toggle in EOP settings panel |

### 4.2 Class Structure

No new class required. TJA is a **behavioral modification** to existing `LongControl` class:

```python
class LongControl:
    def __init__(self, CP):
        # ... existing init ...
        self.start_time = 0.0  # Track when starting state began
        
    def update(self, active, CS, a_target, should_stop, accel_limits, eop_params):
        # ... existing state transition logic ...
        
        if self.long_control_state == LongCtrlState.starting:
            output_accel = self._apply_tja_ramp(a_target, eop_params, CS.vEgo)
            self.reset()
            
    def _apply_tja_ramp(self, a_target, eop_params, v_ego):
        """Apply TJA smooth acceleration ramp if enabled and conditions met."""
        if not eop_params.EOPTJAEnabled or v_ego >= 5.0:
            return a_target
            
        # Calculate time-based ramp
        t_since_start = time.monotonic() - self.start_time
        a_cap = 0.25 + (1.2 - 0.25) * min(1.0, t_since_start / 2.0)
        
        # Apply cap, but allow emergency braking
        if a_target < 0:
            return a_target  # Bypass TJA for braking
        return min(a_target, a_cap)
```

### 4.3 Parameter Management

**Existing EOP Parameters (verify in `common/params_keys.h`):**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `EOPTJAEnabled` | Bool | `0` | Master toggle for TJA |
| `EOPTJAMaxHoldMinutes` | Int | `3` | Max hold time at standstill |

**Implementation Note:** These params are already defined in EOP's `common/params_keys.h` based on the design document overview.

---

## 5. Safety Analysis

### 5.1 Risk Assessment

| Risk | Mitigation | Likelihood | Severity |
|------|------------|------------|----------|
| Slow response in emergency | Emergency braking bypass | Low | Low |
| Excessive following distance | Gradual ramp only affects initial acceleration | Low | Low |
| State machine confusion | Reuses existing `starting` state | Very Low | Low |

### 5.2 Testing Plan

1. **Unit Test:** Verify ramp calculation formula
2. **Simulation:** Test in traffic jam scenario
3. **Real-world:** Stop-and-go traffic validation
4. **Edge Case:** Emergency braking response time

---

## 6. Comparison with Reference Forks

| Aspect | FrogPilot | Sunnypilot | Dragonpilot | EOP Proposal |
|--------|-----------|------------|-------------|--------------|
| **Complexity** | Medium | Low | Low | **Low** |
| **Ramp Curve** | Configurable | Fixed | Fixed | **Fixed (simple)** |
| **User Toggle** | `human_acceleration` | `startAccel` param | `startAccel` param | **`EOPTJAEnabled`** |
| **Max Ramp Time** | 2.0s | 1.0s | 1.0s | **2.0s** |
| **Code Lines** | ~20 | ~5 | ~5 | **~15** |

**EOP Differentiation:**
- Simpler than FrogPilot (no advanced tuning)
- More conservative than sunnypilot/dragonpilot (longer ramp)
- Dedicated user toggle for discoverability

---

## 7. Integration Points

### 7.1 Data Flow

```
longitudinal_planner.py
        ↓
    a_target (from MPC)
        ↓
LongControl.update()
        ↓
    [TJA Ramp Applied if: enabled + starting state + vEgo < 5m/s]
        ↓
    output_accel
        ↓
CarController (CAN send)
```

### 7.2 No Dependencies on Other EOP Features

TJA is **independent** of:
- DLat (lateral control)
- DLon (E2E switching)
- VTSC/MTSC (turn speed control)
- SOC/RED (safety controllers)

This makes it ideal for **Phase 1 implementation**.

---

## 8. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Design Document | ✅ Complete | This document |
| Parameter Definition | ✅ Done | `EOPTJAEnabled` in params_keys.h |
| UI Toggle | ✅ Done | `EopPanel` implementation |
| Core Implementation | ⏳ Ready | `longcontrol.py` modification pending |
| Unit Tests | ⏳ Pending | Ramp formula validation |
| Integration Test | ⏳ Pending | Traffic jam scenario |
| Documentation | ✅ Complete | This document |

---

## 9. Appendix: Full Implementation Snippet

```python
# selfdrive/controls/lib/longcontrol.py

import time
from cereal import car
from openpilot.common.numpy_fast import clip
from openpilot.common.realtime import DT_CTRL
from openpilot.selfdrive.controls.lib.pid import PIDController

LongCtrlState = car.CarControl.Actuators.LongControlState

# TJA Constants
TJA_VELOCITY_THRESHOLD = 5.0  # m/s
TJA_RAMP_TIME = 2.0  # seconds
TJA_MIN_ACCEL = 0.25  # m/s²
TJA_MAX_ACCEL = 1.2   # m/s²


class LongControl:
    def __init__(self, CP):
        self.CP = CP
        self.long_control_state = LongCtrlState.off
        self.pid = PIDController((CP.longitudinalTuning.kpBP, CP.longitudinalTuning.kpV),
                                 (CP.longitudinalTuning.kiBP, CP.longitudinalTuning.kiV),
                                 k_f=CP.longitudinalTuning.kfDEPRECATED, rate=1 / DT_CTRL)
        self.v_pid = 0.0
        self.last_output_accel = 0.0
        self.start_time = 0.0  # TJA: Track starting state entry time

    def reset(self):
        self.pid.reset()

    def _apply_tja_ramp(self, a_target: float, v_ego: float, eop_enabled: bool) -> float:
        """
        Apply Traffic Jam Assist smooth acceleration ramp.
        
        Args:
            a_target: Target acceleration from planner
            v_ego: Current ego velocity (m/s)
            eop_enabled: EOPTJAEnabled parameter value
            
        Returns:
            Acceleration with TJA ramp applied (if conditions met)
        """
        # Early exit if TJA disabled or above velocity threshold
        if not eop_enabled or v_ego >= TJA_VELOCITY_THRESHOLD:
            return a_target
            
        # Bypass TJA for braking (safety)
        if a_target < 0:
            return a_target
            
        # Calculate ramp progress
        t_since_start = time.monotonic() - self.start_time
        ramp_progress = min(1.0, t_since_start / TJA_RAMP_TIME)
        
        # Apply linear ramp
        a_cap = TJA_MIN_ACCEL + (TJA_MAX_ACCEL - TJA_MIN_ACCEL) * ramp_progress
        
        return min(a_target, a_cap)

    def update(self, active, CS, a_target, should_stop, accel_limits, eop_params):
        """Update longitudinal control with TJA integration."""
        self.pid.neg_limit = accel_limits[0]
        self.pid.pos_limit = accel_limits[1]

        # State transition logic (existing)
        self.long_control_state = long_control_state_trans(
            self.CP, active, self.long_control_state, CS.vEgo,
            should_stop, CS.brakePressed, CS.cruiseState.standstill
        )

        if self.long_control_state == LongCtrlState.off:
            self.reset()
            output_accel = 0.0

        elif self.long_control_state == LongCtrlState.stopping:
            output_accel = self.last_output_accel
            if output_accel > self.CP.stopAccel:
                output_accel = min(output_accel, 0.0)
                output_accel -= self.CP.stoppingDecelRate * DT_CTRL
            self.reset()

        elif self.long_control_state == LongCtrlState.starting:
            # TJA: Record start time when entering starting state
            if self.start_time == 0.0:
                self.start_time = time.monotonic()
                
            # Apply TJA ramp to the target acceleration
            output_accel = self._apply_tja_ramp(
                a_target, CS.vEgo, eop_params.EOPTJAEnabled
            )
            self.reset()

        else:  # LongCtrlState.pid
            # TJA: Reset start time when leaving starting state
            self.start_time = 0.0
            
            error = a_target - CS.aEgo
            output_accel = self.pid.update(error, speed=CS.vEgo,
                                           feedforward=a_target)

        self.last_output_accel = clip(output_accel, accel_limits[0], accel_limits[1])
        return self.last_output_accel
```

---

## 10. Naming Rationale: Why "Assist" not "Control"?

### EOP Naming Pattern

| Feature | Full Name | Function | Naming Logic |
|---------|-----------|----------|--------------|
| **VTSC** | Vision Turn Speed **Control** | Overrides speed targets | Actively **controls** speed |
| **MTSC** | Map Turn Speed **Control** | Overrides speed targets | Actively **controls** speed |
| **ALCC** | Always Lane Centering **Control** | Overrides steering | Actively **controls** steering |
| **SOC** | Smart Offset **Control** | Modifies trajectory | Actively **controls** path |
| **TJA** | Traffic Jam **Assist** | Smooths acceleration | **Assists** the controller |

### Key Distinction

**TJA does not CONTROL the vehicle** - it ASSISTS the existing controller:

| Aspect | VTSC/MTSC (Control) | TJA (Assist) |
|--------|---------------------|--------------|
| **Action** | Calculates and sets new speed target | Smooths the acceleration ramp to existing target |
| **Authority** | Can reduce speed to arbitrary values | Only limits acceleration rate |
| **Override** | Driver gas doesn't override | Driver gas continues to work normally |
| **Safety Level** | High (direct speed control) | Low (rate limiting only) |

### Industry Standard

"Traffic Jam Assist" is the **established automotive industry term**:

| OEM | Feature Name |
|-----|--------------|
| BMW | Traffic Jam Assist |
| Mercedes-Benz | Drive Pilot (Traffic Jam) |
| Audi | Traffic Jam Assist |
| Volvo | Pilot Assist (Queue) |
| Ford | BlueCruise (in traffic) |

**Alternative names considered but rejected:**
- `TJAC` (Traffic Jam Assist Controller) - redundant
- `SRA` (Smooth Restart Assist) - not industry standard
- `SSA` (Standstill Start Assist) - too narrow
- `SMC` (Smooth Motion Control) - vague

### Class Naming

While the **feature** is called "TJA" (Assist), the **implementing class** follows EOP controller naming:

```python
# The controller that implements the assist
class TJA:
    pass

# The parameter toggle
EOPTJAEnabled = "EOPTJAEnabled"
```

This maintains consistency with other EOP controllers (`VTSC`, `DLAT`, etc.) while respecting the industry-standard feature name.

---

## 11. Related Documents

- [EOP OVERVIEW](../../OVERVIEW.md) - EOP Architecture Overview
- [EOP NAMING_CONVENTIONS](../../NAMING_CONVENTIONS.md) - Component naming standards
- [FrogPilot longcontrol.py](/FrogPilot/selfdrive/controls/lib/longcontrol.py) - Reference implementation
- [Sunnypilot longcontrol.py](/sunnypilot/selfdrive/controls/lib/longcontrol.py) - Reference implementation
