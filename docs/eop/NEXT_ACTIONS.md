# EOP Next Actions - Code Implementation Status

> **Last Updated:** 2026-03-15 (based on commit ea9c2c68b)  
> **Reality Check:** Parameters/UI defined → Controllers NOT IMPLEMENTED

---

## ⚠️ CRITICAL FINDING: Documentation ≠ Implementation

| Component | Parameters | UI Toggle | Controller Code | Status |
|-----------|------------|-----------|-----------------|--------|
| **ALCC** | ✅ | ✅ | ✅ Partial | Working (controlsd.py) |
| **TJA** | ✅ | ✅ | ❌ NONE | Documented only |
| **VTSC** | ✅ | ✅ | ❌ NONE | Documented only |
| **MTSC** | ✅ | ✅ | ❌ NONE | Blocked on MAPD |
| **LCA** | ✅ | ✅ | ⚠️ Partial | Stock lane change only |
| **DLAT** | ✅ | ✅ | ❌ NONE | Documented only |
| **DLON** | ✅ | ✅ | ❌ NONE | Documented only |
| **NAVD** | ✅ | ✅ | ❌ NONE | Directory doesn't exist |
| **MAPD** | ✅ | ✅ | ❌ NONE | Directory doesn't exist |

**Bottom Line:** 60+ EOP parameters exist, UI toggles work, but controller implementations are MISSING.

---

## What's Actually Implemented (Verified)

### ✅ Fully Working
| Feature | Location | Notes |
|---------|----------|-------|
| **v4l2d** | `system/v4l2d/v4l2d.py` | Camera capture working |
| **gridd** | `selfdrive/gridd/gridd.py` | Stereo depth + NPU models |
| **pathd** | `selfdrive/pathd/pathd.py` | Trajectory + collision avoidance |
| **socketd** | `system/socketd/socketd.py` | SocketCAN bridge |
| **ALCC** | `selfdrive/controls/controlsd.py:94-112` | Always Lane Centering working |

### ⚠️ Partially Implemented
| Feature | Location | What's Missing |
|---------|----------|----------------|
| **LCA** | `selfdrive/pathd/lane_change.py` | No EOP enhancements (nudgeless mode, gap evaluation) |
| **EOP Panel** | `selfdrive/ui/qt/offroad/eop_panel.cc` | All toggles defined but controllers missing |

### ❌ NOT Implemented (Despite Documentation)
| Feature | Claimed Location | Actual Status |
|---------|------------------|---------------|
| **TJA** | `selfdrive/controls/lib/longcontrol.py` | No EOP code; stock `startingState` only |
| **VTSC** | `selfdrive/controls/lib/vtsc.py` | File doesn't exist |
| **MTSC** | `selfdrive/controls/lib/mtsc.py` | File doesn't exist |
| **DLAT** | `selfdrive/controls/lib/dlat.py` | File doesn't exist |
| **DLON** | `selfdrive/controls/lib/dlon.py` | File doesn't exist |
| **NAVD** | `system/navd/navdd.py` | Directory doesn't exist |
| **MAPD** | `system/mapd/mapdd.py` | Directory doesn't exist |

---

## Phase 1: Critical Missing Implementations (Week 1)

### P1.1 TJA - ACTUALLY IMPLEMENT NOW
**Status:** Parameters + UI exist, code missing  
**File:** `selfdrive/controls/lib/longcontrol.py` (modify)

Current stock code (lines 78-80):
```python
elif self.long_control_state == LongCtrlState.starting:
  output_accel = self.CP.startAccel  # Fixed value from car params!
  self.reset()
```

Required EOP addition (~15 lines):
```python
# Add to __init__:
self.tja_start_time = None

# Replace starting block:
elif self.long_control_state == LongCtrlState.starting:
  if self.params.get_bool("EOPTJAEnabled") and CS.vEgo < 5.0:
    if self.tja_start_time is None:
      self.tja_start_time = time.monotonic()
    t_since_start = time.monotonic() - self.tja_start_time
    ramp = min(1.0, t_since_start / 2.0)
    output_accel = 0.25 + (1.2 - 0.25) * ramp  # 0.25→1.2 over 2s
  else:
    output_accel = self.CP.startAccel
    self.tja_start_time = None
  self.reset()
```

**Test:** Enable EOPTJAEnabled, stop in traffic, resume - should feel smooth.

---

### P1.2 VTSC - CREATE CONTROLLER
**Status:** Parameters + UI exist, controller missing  
**New File:** `selfdrive/controls/lib/vtsc.py`

Required implementation (~150 lines):
```python
class VTSC:
  def __init__(self):
    self.params = Params()
    self.state = VTSCState.disabled
    # ... see VTSC.md for full spec
    
  def update(self, model_v2, v_ego):
    if not self.params.get_bool("EOPVTSCEnabled"):
      return None
    # Calculate curvature from modelV2.path
    # 5-state state machine
    # Return speed target
```

**Integration:** Call from `longitudinal_planner.py` near line 119 (where `limit_accel_in_turns` is called).

---

### P1.3 NAVD - CREATE DAEMON
**Status:** Parameters + UI exist, daemon missing  
**New Directory:** `system/navd/`

Required files:
```
system/navd/
├── __init__.py
├── navdd.py      # BLE GATT service
├── route_parser.py  # Parse HERE/Mapbox data
└── README.md
```

Minimum implementation (~200 lines):
```python
# system/navd/navdd.py
class NavDD:
  def __init__(self):
    self.pm = messaging.PubMaster(['navInstruction', 'navRoute'])
    # Setup BLE GATT service
    
  def run(self):
    while True:
      # Receive route from mobile app via BLE
      # Parse and publish cereal messages
      # Rate: 1 Hz updates
```

**Note:** NAVD is NOT blocking anything immediately - can be Week 2.

---

## Phase 2: Core Controllers (Week 2-3)

### P2.1 LCA Enhancements
**Status:** Stock lane change works, EOP enhancements missing  
**Files:** 
- Modify: `selfdrive/controls/lib/desire_helper.py`
- Modify: `selfdrive/pathd/lane_change.py`

Missing EOP features:
- Nudgeless mode (EOPAutoLaneChange parameter exists)
- TTC-based gap evaluation
- Lane width validation (EOPMinimumLaneWidth parameter exists)
- Delay timer (EOPLaneChangeDelay parameter exists)

---

### P2.2 DLAT Controller
**Status:** Parameters + UI exist, controller missing  
**New File:** `selfdrive/controls/lib/dlat.py`

The UI has `EOPDLatMode` (Laneful/Auto/Laneless) but NO implementation.

Required: State machine + lane confidence calculation from modelV2.

---

### P2.3 DLON Controller
**Status:** Parameters + UI exist, controller missing  
**New File:** `selfdrive/controls/lib/dlon.py`

The UI has `EOPDLonEnabled` and `EOPDLonMode` but NO implementation.

Required: Mode transition manager + trigger detectors.

---

## Phase 3: Infrastructure (Week 4)

### P3.1 MAPD Daemon
**Status:** Parameters + UI exist, daemon missing  
**New Directory:** `system/mapd/`

**⚠️ CRITICAL PATH:** Blocks MTSC/MSLC.

Required files:
```
system/mapd/
├── __init__.py
├── mapdd.py           # Main daemon
├── osm_client.py      # Overpass API client
├── geohash_cache.py   # SQLite caching
├── curvature_extract.py  # OSM node geometry
└── README.md
```

---

## Implementation Priority Matrix

| Priority | Feature | Effort | Impact | Blocked By |
|----------|---------|--------|--------|------------|
| **P0** | TJA | 2 hrs | High | Nothing |
| **P1** | VTSC | 1 day | High | Nothing |
| **P1** | LCA | 2 days | High | Nothing |
| **P2** | DLAT | 2 days | Medium | Nothing |
| **P2** | DLON | 3 days | Medium | Nothing |
| **P3** | NAVD | 3 days | Low | Nothing |
| **P4** | MAPD | 5 days | High | Nothing |
| **P5** | MTSC | 1 day | Medium | MAPD |
| **P5** | MSLC | 1 day | Medium | MAPD |

---

## File Creation Checklist

### Week 1
- [ ] Modify `selfdrive/controls/lib/longcontrol.py` (TJA)
- [ ] Create `selfdrive/controls/lib/vtsc.py`
- [ ] Modify `selfdrive/controls/lib/longitudinal_planner.py` (integrate VTSC)

### Week 2
- [ ] Modify `selfdrive/controls/lib/desire_helper.py` (LCA enhancements)
- [ ] Modify `selfdrive/pathd/lane_change.py` (LCA gap evaluation)
- [ ] Create `selfdrive/controls/lib/dlat.py`
- [ ] Modify `selfdrive/controls/controlsd.py` (integrate DLAT)

### Week 3
- [ ] Create `selfdrive/controls/lib/dlon.py`
- [ ] Modify `selfdrive/controls/lib/longitudinal_planner.py` (integrate DLON)

### Week 4
- [ ] Create `system/mapd/` directory and files
- [ ] Create `system/navd/` directory and files

---

## Document Status Update

**ALL design documents are complete and ready for implementation.**

The gap is between documentation and code. Every feature listed above has:
- ✅ Complete design document in `docs/eop/`
- ✅ Parameter defined in `common/params_keys.h`
- ✅ UI toggle in `selfdrive/ui/qt/offroad/eop_panel.cc`
- ❌ **Missing: Actual controller/implementation code**

---

## Recommended First Action

**START WITH TJA** - It's the simplest and requires only modifying an existing file:

```bash
# 1. Open existing file
nano selfdrive/controls/lib/longcontrol.py

# 2. Add TJA ramp logic (~15 lines)
# 3. Test in traffic jam scenario
# 4. Commit: "feat(controls): implement TJA progressive acceleration ramp"
```

Then move to VTSC (new file, but well-defined math).

---

## Related Documents

- [DESIGN_STATUS.md](./DESIGN_STATUS.md) - Full component matrix
- [controllers/core/TJA.md](./controllers/core/TJA.md) - TJA design spec
- [controllers/core/VTSC.md](./controllers/core/VTSC.md) - VTSC design spec
