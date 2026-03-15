# EOP Implementation Tracking

> **Project:** EnhancedOpenPilot (EOP) for RK3588  
> **Last Updated:** 2026-03-15  
> **Naming Standard:** `EOP*` params, `<feature>.py` files, `<FEATURE>` classes

---

## Quick Status Dashboard

| Component | Design | Params | UI | Code | Tested | Status |
|-----------|--------|--------|----|----|--------|--------|
| **Hardware Base** | ✅ | N/A | N/A | ✅ | ✅ | **COMPLETE** |
| **ALCC** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **TJA** | ✅ | ✅ | ✅ | ✅ | ⬜ | **IMPLEMENTED** |
| **VTSC** | ✅ | ✅ | ✅ | ✅ | ⬜ | **IMPLEMENTED** |
| **LCA** | ✅ | ✅ | ✅ | ⚠️ | ⬜ | **ENHANCEMENTS NEEDED** |
| **DLAT** | ✅ | ✅ | ✅ | ⬜ | ⬜ | **READY** |
| **DLON** | ✅ | ✅ | ✅ | ⬜ | ⬜ | **READY** |
| **NAVD** | ✅ | ✅ | ✅ | ⬜ | ⬜ | **READY** |
| **MAPD** | ✅ | ✅ | ✅ | ⬜ | ⬜ | **READY** |
| **MTSC** | ✅ | ⬜ | ⬜ | ⬜ | ⬜ | **BLOCKED** |
| **MSLC** | ✅ | ⬜ | ⬜ | ⬜ | ⬜ | **BLOCKED** |
| **SOC** | ✅ | ✅ | ✅ | ✅ | ⬜ | **COMPLETE** |

---

## Naming Convention (FINAL)

| Element | Pattern | Examples |
|---------|---------|----------|
| **Parameters** | `EOP<Feature><Param>` | `EOPTJAEnabled`, `EOPVTSCEnabled`, `EOPSOCControllerEnabled` |
| **Files** | `<feature>.py` | `tja.py`, `vtsc.py`, `soc.py`, `dlat.py` |
| **Classes** | `<FEATURE>` (NO suffix) | `class TJA:`, `class VTSC:`, `class SOC:` |
| **Functions** | `snake_case` | `apply_ramp()`, `calculate_speed()` |

---

## Phase 1: Quick Wins (Week 1)

### 1.1 TJA - Traffic Jam Assist 🎯 PRIORITY 1

| Item | Status | Notes |
|------|--------|-------|
| Design Doc | ✅ | [TJA.md](./controllers/core/TJA.md) |
| Parameters | ✅ | `EOPTJAEnabled`, `EOPTJAMaxHoldMinutes` |
| UI Toggle | ✅ | `eop_panel.cc` lines 260-265 |
| **Implementation** | ⬜ | **NOT STARTED** |

**Files to Modify:**
- `selfdrive/controls/lib/longcontrol.py`

**Implementation:** ✅ COMPLETE

```bash
# Test in traffic jam scenario:
# 1. Enable EOPTJAEnabled in EOP Panel
# 2. Stop in traffic
# 3. Resume and verify smooth acceleration (0.25→1.2 m/s² over 2s)
# 4. Check that normal behavior returns after 2 seconds or above 5 m/s
```

**Code Location:** `selfdrive/controls/lib/longcontrol.py`

**Key Changes:**
- Added `_apply_tja_ramp()` method
- Modified `starting` state handling
- Reads `EOPTJAEnabled` parameter
- Progressive ramp: 0.25→1.2 m/s² over 2 seconds

---

### 1.2 VTSC - Vision Turn Speed Control 🎯 PRIORITY 2

| Item | Status | Notes |
|------|--------|-------|
| Design Doc | ✅ | [VTSC.md](./controllers/core/VTSC.md) |
| Parameters | ✅ | `EOPVTSCEnabled`, `EOPTSCTargetLatAccel` |
| UI Toggle | ✅ | `eop_panel.cc` lines 232-235 |
| **Implementation** | ⬜ | **NOT STARTED** |

**Files to Create/Modify:**
- Create: `selfdrive/controls/lib/vtsc.py`
- Modify: `selfdrive/controls/lib/longitudinal_planner.py`

**Implementation Steps:**

1. **Create `vtsc.py`:**
```python
# selfdrive/controls/lib/vtsc.py
import numpy as np
from enum import Enum
from openpilot.common.params import Params

class VTSCState(Enum):
    disabled = 0
    enabled = 1
    entering = 2
    turning = 3
    leaving = 4

class VTSC:
    def __init__(self):
        self.params = Params()
        self.state = VTSCState.disabled
        self.max_pred_lat_acc = 0.0
        
    def update(self, model_v2, v_ego):
        if not self.params.get_bool("EOPVTSCEnabled"):
            return None, self.state
            
        a_comfort = float(self.params.get("EOPTSCTargetLatAccel") or 1.8)
        
        # Calculate curvature from modelV2.path
        # Update state machine
        # Return (speed_target, state)
        pass
```

2. **Integrate into `longitudinal_planner.py`:**
```python
# Import at top
from openpilot.selfdrive.controls.lib.vtsc import VTSC

# In __init__:
self.vtsc = VTSC()

# In update(), after calculating accel_clip:
vtsc_speed, vtsc_state = self.vtsc.update(model_v2, v_ego)
if vtsc_speed is not None:
    accel_clip = (min(accel_clip[0], ...), min(accel_clip[1], ...))
```

**Test:** Highway curves - verify speed reduction before entry  
**Estimated:** 1-2 days

---

### 1.3 LCA Enhancements - Lane Change Assist 🎯 PRIORITY 3

| Item | Status | Notes |
|------|--------|-------|
| Design Doc | ✅ | [LCA.md](./controllers/core/LCA.md) |
| Parameters | ✅ | `EOPLCAControllerEnabled`, `EOPAutoLaneChange`, `EOPLaneChangeDelay`, `EOPMinimumLaneWidth` |
| UI Toggle | ✅ | `eop_panel.cc` lines 44-48, 65-73 |
| Stock Implementation | ✅ | `desire_helper.py`, `lane_change.py` |
| **EOP Enhancements** | ⬜ | **NOT STARTED** |

**Files to Modify:**
- `selfdrive/controls/lib/desire_helper.py`
- `selfdrive/pathd/lane_change.py`

**Implementation Steps:**

1. **In `desire_helper.py`:**
```python
# Add nudgeless mode support
from openpilot.common.params import Params

class DesireHelper:
    def __init__(self):
        self.params = Params()
        # ... existing init ...
        
    def update(self, carstate, lateral_active, lane_change_prob):
        # ... existing code ...
        
        # Add nudgeless mode check
        auto_lane_change = self.params.get_bool("EOPAutoLaneChange")
        if auto_lane_change and not torque_applied:
            # Allow lane change without nudge
            pass
```

2. **In `lane_change.py`:**
```python
# Add TTC-based gap evaluation
# Add lane width validation
# Add delay timer
```

**Test:** Highway lane changes with gap check  
**Estimated:** 2-3 days

---

## Phase 2: Core Intelligence (Week 2-3)

### 2.1 DLAT - Dynamic Lateral Profile

| Item | Status | Notes |
|------|--------|-------|
| Design Doc | ✅ | [DLAT.md](./controllers/core/DLAT.md) |
| Parameters | ✅ | `EOPDLatMode`, `EOPDLPCurvesEnabled` |
| UI Toggle | ✅ | `eop_panel.cc` lines 86-92 |
| **Implementation** | ⬜ | **NOT STARTED** |

**Files:**
- Create: `selfdrive/controls/lib/dlat.py` → `class DLAT:`
- Modify: `selfdrive/controls/controlsd.py`

**Estimated:** 2-3 days

---

### 2.2 DLON - Dynamic Longitudinal Profile

| Item | Status | Notes |
|------|--------|-------|
| Design Doc | ✅ | [DLON.md](./controllers/core/DLON.md) |
| Parameters | ✅ | `EOPDLonEnabled`, `EOPDLonMode` |
| UI Toggle | ✅ | `eop_panel.cc` lines 226-230 |
| **Implementation** | ⬜ | **NOT STARTED** |

**Files:**
- Create: `selfdrive/controls/lib/dlon.py` → `class DLON:`
- Modify: `selfdrive/controls/lib/longitudinal_planner.py`

**Estimated:** 3-4 days

---

## Phase 3: Infrastructure (Week 4-5)

### 3.1 NAVD - Navigation Daemon

| Item | Status | Notes |
|------|--------|-------|
| Design Doc | ✅ | [NAVD.md](./daemons/core/NAVD.md) |
| Parameters | ✅ | `EOPNavEnabled`, `EOPNavSource` |
| UI Toggle | ✅ | `eop_panel.cc` lines 247-250 |
| **Implementation** | ⬜ | **NOT STARTED** |

**Files:**
- Create: `system/navd/navdd.py` → `class NavDD:`
- Create: `system/navd/__init__.py`
- Modify: `system/manager/process_config.py`

**Estimated:** 3-4 days

---

### 3.2 MAPD - Map Daemon ⛔ CRITICAL PATH

| Item | Status | Notes |
|------|--------|-------|
| Design Doc | ✅ | [MAPD.md](./daemons/core/MAPD.md) |
| Parameters | ✅ | `EOPMapdEnabled` |
| UI Toggle | ✅ | `eop_panel.cc` lines 242-245 |
| **Implementation** | ⬜ | **NOT STARTED** |

**Files:**
- Create: `system/mapd/mapdd.py` → `class MapDD:`
- Create: `system/mapd/__init__.py`
- Create: `system/mapd/osm_client.py`
- Modify: `system/manager/process_config.py`

**Blocks:** MTSC, MSLC  
**Estimated:** 5-7 days

---

## Implementation Log

### 2026-03-15: Naming Standard Finalized
- ✅ Parameters: `EOP*` prefix (61 params)
- ✅ Files: `<feature>.py` (e.g., `tja.py`, `soc.py`)
- ✅ Classes: `<FEATURE>` (e.g., `class TJA:`, `class VTSC:`, `class SOC:`)
- ✅ SOC: `pathd/soc.py` with `class SOC:` implemented

---

## Next Action

**START WITH TJA:**

```bash
# 1. Edit longcontrol.py
cd /home/vcar/pilot/openpilot
nano selfdrive/controls/lib/longcontrol.py

# 2. Add imports at top:
# import time
# from openpilot.common.params import Params

# 3. Add to LongControl.__init__:
# self.start_time = 0.0
# self.params = Params()

# 4. Modify starting state handling (lines 78-80)
# 5. Test in vehicle
# 6. Update this tracking doc: Mark TJA as ✅ Implemented
```

---

## Document References

| Document | Purpose |
|----------|---------|
| [NEXT_ACTIONS.md](./NEXT_ACTIONS.md) | Detailed implementation guide |
| [DESIGN_STATUS.md](./DESIGN_STATUS.md) | Component status matrix |
| [NAMING_CONVENTIONS.md](./NAMING_CONVENTIONS.md) | Naming standards |
