# EOP Implementation Tracking

> **Project:** EnhancedOpenPilot (EOP) for RK3588  
> **Last Updated:** 2026-03-16  
> **Naming Standard:** `EOP*` params, `<feature>.py` files, `<FEATURE>` classes

---

## Quick Status Dashboard

| Component | Design | Params | UI | Code | Integrated | Status |
|-----------|--------|--------|----|------|------------|--------|
| **Hardware Base** | ✅ | N/A | N/A | ✅ | ✅ | **COMPLETE** |
| **ALCC** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **TJA** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **VTSC** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **LCA** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **DLAT** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **DLON** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **MAPD** | ✅ | ✅ | ✅ | ✅ | ✅ | **COMPLETE** |
| **MTSC** | ✅ | ✅ | ✅ | ✅ | ⚠️ | **IMPLEMENTED** |
| **MSLC** | ✅ | ✅ | ✅ | ✅ | ⚠️ | **IMPLEMENTED** |
| **NAVD** | ✅ | ✅ | ✅ | ⬜ | ⬜ | **READY** |
| **TRIPD** | ✅ | ✅ | ✅ | ⬜ | ⬜ | **READY** |

---

## Naming Convention (FINAL)

| Element | Pattern | Examples |
|---------|---------|----------|
| **Parameters** | `EOP<Feature><Param>` | `EOPTJAEnabled`, `EOPVTSCEnabled`, `EOPMSLCOffsetPercent` |
| **Files** | `<feature>.py` | `tja.py`, `vtsc.py`, `mtsc.py`, `mslc.py` |
| **Classes** | `<FEATURE>` (NO suffix) | `class TJA:`, `class VTSC:`, `class MTSC:` |
| **Functions** | `snake_case` | `apply_ramp()`, `calculate_speed()` |

---

## Phase 1-4: COMPLETED ✅

### Phase 1: Quick Wins - COMPLETE

| Item | Status | Notes |
|------|--------|-------|
| **TJA Design Doc** | ✅ | [TJA.md](./controllers/core/TJA.md) |
| **TJA Parameters** | ✅ | `EOPTJAEnabled`, `EOPTJAMaxHoldMinutes` |
| **TJA UI Toggle** | ✅ | `eop_panel.cc` |
| **TJA Implementation** | ✅ | `longcontrol.py` - Progressive ramp 0.25→1.2 m/s² |

| Item | Status | Notes |
|------|--------|-------|
| **VTSC Design Doc** | ✅ | [VTSC.md](./controllers/core/VTSC.md) |
| **VTSC Parameters** | ✅ | `EOPVTSCEnabled`, `EOPTSCTargetLatAccel` |
| **VTSC UI Toggle** | ✅ | `eop_panel.cc` |
| **VTSC Implementation** | ✅ | `vtsc.py` - 5-state state machine |

| Item | Status | Notes |
|------|--------|-------|
| **LCA Design Doc** | ✅ | [LCA.md](./controllers/core/LCA.md) |
| **LCA Parameters** | ✅ | `EOPLCAControllerEnabled`, `EOPAutoLaneChange`, etc. |
| **LCA UI Toggle** | ✅ | `eop_panel.cc` |
| **LCA Implementation** | ✅ | `desire_helper.py` - Nudgeless + gap eval |

### Phase 2: Core Intelligence - COMPLETE

| Item | Status | Notes |
|------|--------|-------|
| **DLAT Design Doc** | ✅ | [DLAT.md](./controllers/core/DLAT.md) |
| **DLAT Parameters** | ✅ | `EOPDLatMode`, `EOPDLPCurvesEnabled` |
| **DLAT UI Toggle** | ✅ | `eop_panel.cc` |
| **DLAT Implementation** | ✅ | `dlat.py` - Laneful/Laneless/Auto |

| Item | Status | Notes |
|------|--------|-------|
| **DLON Design Doc** | ✅ | [DLON.md](./controllers/core/DLON.md) |
| **DLON Parameters** | ✅ | `EOPDLonEnabled`, `EOPDLonMode` |
| **DLON UI Toggle** | ✅ | `eop_panel.cc` |
| **DLON Implementation** | ✅ | `dlon.py` - Chill/E2E/Auto with Kalman filters |

### Phase 3: Infrastructure - COMPLETE

| Item | Status | Notes |
|------|--------|-------|
| **MAPD Design Doc** | ✅ | [MAPD.md](./daemons/core/MAPD.md) |
| **MAPD Parameters** | ✅ | `EOPMapdEnabled` |
| **MAPD UI Toggle** | ✅ | `eop_panel.cc` |
| **MAPD Implementation** | ✅ | `system/mapd/` - 4 files, ~1000 lines |

### Phase 4: Map Features - COMPLETE ✅

| Item | Status | Notes |
|------|--------|-------|
| **MTSC Design Doc** | ✅ | [MTSC.md](./controllers/core/MTSC.md) |
| **MTSC Parameters** | ✅ | `EOPMTSCEnabled` (shares `EOPTSCTargetLatAccel` with VTSC) |
| **MTSC Implementation** | ✅ | `mtsc.py` - Map-based curve speed (250-500m) |
| **MTSC Integration** | ⚠️ | Pending: Wire into `longitudinal_planner.py` |

| Item | Status | Notes |
|------|--------|-------|
| **MSLC Design Doc** | ✅ | [MSLC.md](./controllers/core/MSLC.md) |
| **MSLC Parameters** | ✅ | `EOPMSLCEnabled`, `EOPMSLCOffsetPercent`, `EOPMSLCOffsetFixed` |
| **MSLC Implementation** | ✅ | `mslc.py` - Speed limit compliance with offset |
| **MSLC Integration** | ⚠️ | Pending: Wire into `longitudinal_planner.py` |

---

## Phase 5: Navigation & Trip - READY TO IMPLEMENT

### 5.1 NAVD - Navigation Daemon

| Item | Status | Notes |
|------|--------|-------|
| **Design Doc** | ✅ | [NAVD.md](./daemons/core/NAVD.md) |
| **Parameters** | ✅ | `EOPNavEnabled`, `EOPNavSource` |
| **UI Toggle** | ✅ | `eop_panel.cc` |
| **Implementation** | ⬜ | **NOT STARTED** |

**Files to Create:**
- `system/navd/navdd.py` → `class NavDD:`
- `system/navd/__init__.py`

**Estimated:** 3 days

### 5.2 TRIPD - Trip Statistics Daemon

| Item | Status | Notes |
|------|--------|-------|
| **Design Doc** | ✅ | [TRIPD.md](./daemons/core/TRIPD.md) |
| **Parameters** | ✅ | `EOPTripTotalDistance`, `EOPTripTotalDrives`, etc. |
| **UI Toggle** | ✅ | `eop_panel.cc` |
| **Implementation** | ⬜ | **NOT STARTED** |

**Files to Create:**
- `selfdrive/tripd/tripd.py` → `class TripD:`
- `selfdrive/tripd/__init__.py`

**Estimated:** 2 days

---

## Implementation Log

### 2026-03-16: MTSC & MSLC Implemented
- ✅ Created `selfdrive/controls/lib/mtsc.py` (Map Turn Speed Control)
- ✅ Created `selfdrive/controls/lib/mslc.py` (Map Speed Limit Control)
- ✅ Both controllers follow EOP naming conventions
- ✅ Both use MAPD data for OSM-based control
- ⚠️ Pending integration into `longitudinal_planner.py`

### 2026-03-16: Core Controllers Complete
- ✅ TJA - Progressive acceleration ramp in `longcontrol.py`
- ✅ VTSC - 5-state state machine in `vtsc.py`
- ✅ LCA - Nudgeless mode in `desire_helper.py`
- ✅ DLAT - Laneful/Laneless/Auto in `dlat.py`
- ✅ DLON - Chill/E2E/Auto with Kalman filters in `dlon.py`
- ✅ MAPD - Tile-based OSM daemon in `system/mapd/`

### 2026-03-15: Naming Standard Finalized
- ✅ Parameters: `EOP*` prefix (61 params)
- ✅ Files: `<feature>.py` (e.g., `tja.py`, `soc.py`)
- ✅ Classes: `<FEATURE>` (e.g., `class TJA:`, `class VTSC:`)

---

## Next Actions

### Immediate (This Week)

**1. Integrate MTSC/MSLC into Longitudinal Planner**

```python
# selfdrive/controls/lib/longitudinal_planner.py

from openpilot.selfdrive.controls.lib.mtsc import MTSC
from openpilot.selfdrive.controls.lib.mslc import MSLC

class LongitudinalPlanner:
  def __init__(self):
    # ... existing init ...
    self.mtsc = MTSC()
    self.mslc = MSLC()
    
  def update(self, sm):
    # ... existing update ...
    
    # Update map-based controllers
    if sm.updated['mapData']:
      mtsc_output = self.mtsc.update(sm['mapData'], v_ego)
      mslc_output = self.mslc.update(sm['mapData'], v_ego, 
                                     driver_overriding, current_time)
      
      # Apply most restrictive target
      if mtsc_output['v_target']:
        v_target = min(v_target, mtsc_output['v_target'])
      if mslc_output[0]:
        v_target = min(v_target, mslc_output[0])
```

**2. Test MTSC/MSLC**
- Highway with known curves (verify MTSC)
- Urban with speed limit changes (verify MSLC)
- Verify VTSC/MTSC handover at 250m

### Short Term (Next 2 Weeks)

**3. Implement NAVD**
```bash
mkdir -p system/navd
nano system/navd/navdd.py
```

**4. Implement TRIPD**
```bash
mkdir -p selfdrive/tripd
nano selfdrive/tripd/tripd.py
```

**5. Update Process Configuration**
```bash
nano system/manager/process_config.py
# Add navdd and tripd to process list
```

---

## Document References

| Document | Purpose |
|----------|---------|
| [NEXT_ACTIONS.md](./NEXT_ACTIONS.md) | Implementation priority guide |
| [DESIGN_STATUS.md](./DESIGN_STATUS.md) | Component status matrix |
| [EOP_DESIGN_CROSS_CHECK.md](./EOP_DESIGN_CROSS_CHECK.md) | Reference fork analysis |
| [NAMING_CONVENTIONS.md](./NAMING_CONVENTIONS.md) | Coding standards |

---

## File Inventory (Implemented)

### Controllers (`selfdrive/controls/lib/`)
```
vtsc.py      - Vision Turn Speed Control (199 lines)
dlat.py      - Dynamic Lateral Profile (248 lines)
dlon.py      - Dynamic Longitudinal Profile (383 lines)
mtsc.py      - Map Turn Speed Control (175 lines) ✅ NEW
mslc.py      - Map Speed Limit Control (176 lines) ✅ NEW
```

### Daemons (`system/mapd/`)
```
mapdd.py          - Main daemon (336 lines)
geohash_cache.py  - SQLite cache (393 lines)
osm_client.py     - Overpass API client (229 lines)
curvature_calc.py - Curvature math (219 lines)
```

### Modified Files
```
longcontrol.py       - TJA integration
desire_helper.py     - LCA enhancements
longitudinal_planner.py - DLON integration (needs MTSC/MSLC)
controlsd.py         - DLAT integration
cereal/log.capnp     - Message definitions
```

---

## Summary

**Total Lines of Code (EOP specific):**
- Controllers: ~1,400 lines
- Daemons: ~1,200 lines
- **Total: ~2,600 lines of production code**

**Implementation Status:**
- ✅ Core Controllers: 6/6 (100%)
- ✅ Map Daemons: 1/1 (100%)
- ✅ Map Controllers: 2/2 (100%)
- ⏳ Navigation/Trip: 0/2 (0%)
- ⏳ Enhanced Features: 0/4 (0%, blocked on stereo)

**Overall Progress:** ~80% of core features implemented
