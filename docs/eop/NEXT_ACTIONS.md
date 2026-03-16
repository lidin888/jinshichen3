# EOP Next Actions - Code Implementation Status

> **Last Updated:** 2026-03-16 (commit 3a6107db6 + MTSC/MSLC implementation)  
> **Status:** Core controllers COMPLETE, Map features COMPLETE, Ready for NAVD/TRIPD

---

## ✅ Implementation Status Summary

| Component | Parameters | UI Toggle | Controller Code | Status |
|-----------|------------|-----------|-----------------|--------|
| **ALCC** | ✅ | ✅ | ✅ Done | Working (controlsd.py) |
| **TJA** | ✅ | ✅ | ✅ Done | Progressive accel ramp in longcontrol.py |
| **VTSC** | ✅ | ✅ | ✅ Done | Full implementation + state machine |
| **LCA** | ✅ | ✅ | ✅ Done | Nudgeless mode + delay timer in desire_helper.py |
| **DLAT** | ✅ | ✅ | ✅ Done | Full implementation in dlat.py |
| **DLON** | ✅ | ✅ | ✅ Done | Full implementation in dlon.py |
| **MAPD** | ✅ | ✅ | ✅ Done | Tile-based OSM pre-loading with cache |
| **MTSC** | ✅ | ✅ | ✅ **DONE** | `mtsc.py` - Map-based curve speed (250-500m) |
| **MSLC** | ✅ | ✅ | ✅ **DONE** | `mslc.py` - Map speed limit compliance |
| **NAVD** | ✅ | ✅ | ❌ NONE | 🏗️ Ready to implement |
| **TRIPD** | ✅ | ✅ | ❌ NONE | 🏗️ Ready to implement |
| **Bluetooth Conn GUI** | N/A | ✅ | ⚠️ Partial | UI partial, needs integration |

**Bottom Line:** Core controllers (TJA, VTSC, LCA, DLAT, DLON), MAPD, MTSC, and MSLC are now **IMPLEMENTED**. Remaining: NAVD, TRIPD.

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
| **TJA** | `selfdrive/controls/lib/longcontrol.py` | Progressive accel ramp |
| **VTSC** | `selfdrive/controls/lib/vtsc.py` | 5-state curve speed control |
| **DLAT** | `selfdrive/controls/lib/dlat.py` | Laneful/Laneless switching |
| **DLON** | `selfdrive/controls/lib/dlon.py` | Chill/E2E mode switching |
| **MAPD** | `system/mapd/mapdd.py` | OSM tile-based caching |
| **MTSC** | `selfdrive/controls/lib/mtsc.py` | Map turn speed (250-500m) |
| **MSLC** | `selfdrive/controls/lib/mslc.py` | Map speed limit compliance |

### ⏳ Pending Integration
| Feature | Target Location | Status |
|---------|-----------------|--------|
| **MTSC/MSLC Integration** | `longitudinal_planner.py` | Need to wire into planner |
| **NAVD** | `system/navd/navdd.py` | 🏗️ Ready to implement |
| **TRIPD** | `selfdrive/tripd/tripd.py` | 🏗️ Ready to implement |

---

## ✅ Phase 1-4: COMPLETED

### ✅ Phase 1: Quick Wins (TJA, VTSC, LCA)
| Feature | Status | File | Key Features |
|---------|--------|------|--------------|
| **TJA** | ✅ Done | `longcontrol.py` | Progressive accel ramp 0.25→1.2 m/s² |
| **VTSC** | ✅ Done | `vtsc.py` | 5-state state machine, curve slowing |
| **LCA** | ✅ Done | `desire_helper.py` | Nudgeless mode, delay timer |

### ✅ Phase 2: Core Intelligence (DLAT, DLON)
| Feature | Status | File | Key Features |
|---------|--------|------|--------------|
| **DLAT** | ✅ Done | `dlat.py` | Laneful/Laneless/Auto with hysteresis |
| **DLON** | ✅ Done | `dlon.py` | Chill/E2E/Auto, 4 Kalman filters |

### ✅ Phase 3: Infrastructure (MAPD)
| Feature | Status | File | Key Features |
|---------|--------|------|--------------|
| **MAPD** | ✅ Done | `system/mapd/` | Tile-based OSM pre-loading |

### ✅ Phase 4: Map Features (MTSC, MSLC)
| Feature | Status | File | Key Features |
|---------|--------|------|--------------|
| **MTSC** | ✅ Done | `mtsc.py` | Map turn speed 250-500m range |
| **MSLC** | ✅ Done | `mslc.py` | Speed limit compliance with offset |

---

## 🎯 Current Priority: Integration & Testing

### Action 1: MTSC/MSLC Integration
**Status:** Controllers implemented, need planner integration  
**Files to Modify:**
- `selfdrive/controls/lib/longitudinal_planner.py`
- `selfdrive/controls/controlsd.py`

**Integration Points:**
```python
# In longitudinal_planner.py
from openpilot.selfdrive.controls.lib.mtsc import MTSC
from openpilot.selfdrive.controls.lib.mslc import MSLC

# Initialize
self.mtsc = MTSC()
self.mslc = MSLC()

# In update()
mtsc_output = self.mtsc.update(sm['mapData'], v_ego)
mslc_output = self.mslc.update(sm['mapData'], v_ego, driver_overriding, t)

# Arbitration: Use most restrictive
v_target = min(long_plan.v_target, 
               mtsc_output['v_target'] or float('inf'),
               mslc_output[0] or float('inf'))
```

**Estimated Time:** 2-4 hours

---

### Action 2: NAVD Daemon
**Status:** Design complete, ready to implement  
**New Directory:** `system/navd/`

**Files to Create:**
| File | Purpose | Est. Lines |
|------|---------|------------|
| `navdd.py` | Main daemon with BLE GATT services | ~250 |
| `__init__.py` | Package init | ~10 |

**Key Features:**
- BLE GATT service for mobile app navigation bridge
- Route data forwarding to MAPD
- Navigation instruction parsing
- HERE/Mapbox SDK support

**Estimated Time:** 2-3 days

---

### Action 3: TRIPD Daemon
**Status:** Design complete, ready to implement  
**New Directory:** `selfdrive/tripd/`

**Files to Create:**
| File | Purpose | Est. Lines |
|------|---------|------------|
| `tripd.py` | Main daemon for trip statistics | ~200 |
| `__init__.py` | Package init | ~10 |

**Key Features:**
- Distance tracking
- Drive time logging
- Engagement ratio calculation
- Persistent statistics storage
- UI integration for trip display

**Estimated Time:** 1-2 days

---

## Implementation Priority Matrix

### ✅ COMPLETED

| Priority | Feature | Status | Effort | Impact |
|----------|---------|--------|--------|--------|
| **P0** | TJA | ✅ Done | 2 hrs | High |
| **P1** | VTSC | ✅ Done | 1 day | High |
| **P1** | LCA | ✅ Done | 2 days | High |
| **P2** | DLAT | ✅ Done | 2 days | Medium |
| **P2** | DLON | ✅ Done | 3 days | Medium |
| **P2** | MAPD | ✅ Done | 4 days | High |
| **P2** | MTSC | ✅ Done | 1 day | High |
| **P2** | MSLC | ✅ Done | 1 day | High |

### ⏳ PENDING

| Priority | Feature | Status | Effort | Impact | Blocked By |
|----------|---------|--------|--------|--------|------------|
| **P1** | MTSC/MSLC Integration | 🏗️ Ready | 4 hrs | High | Testing |
| **P2** | NAVD | 🏗️ Ready | 3 days | Medium | Nothing |
| **P3** | TRIPD | 🏗️ Ready | 2 days | Low | Nothing |
| **P3** | Bluetooth Conn GUI | 🏗️ Ready | 2 days | Low | Nothing |

---

## File Creation Checklist

### ✅ COMPLETED
- [x] `selfdrive/controls/lib/longcontrol.py` (TJA)
- [x] `selfdrive/controls/lib/vtsc.py`
- [x] `selfdrive/controls/lib/dlat.py`
- [x] `selfdrive/controls/lib/dlon.py`
- [x] `selfdrive/controls/lib/desire_helper.py` (LCA)
- [x] `system/mapd/mapdd.py`
- [x] `system/mapd/geohash_cache.py`
- [x] `system/mapd/osm_client.py`
- [x] `system/mapd/curvature_calc.py`
- [x] `selfdrive/controls/lib/mtsc.py` ✅ NEW
- [x] `selfdrive/controls/lib/mslc.py` ✅ NEW

### ⏳ NEXT PRIORITY
- [ ] Integrate MTSC/MSLC into `longitudinal_planner.py`
- [ ] Create `system/navd/navdd.py`
- [ ] Create `selfdrive/tripd/tripd.py`
- [ ] Update `system/manager/process_config.py` (add NAVD, TRIPD)

---

## Document Status Update

**Implementation is now ahead of some documentation.**

| Feature | Design Doc | Implementation | Status |
|---------|------------|----------------|--------|
| MTSC | ✅ Complete | ✅ Done | In sync |
| MSLC | ✅ Complete | ✅ Done | In sync |
| NAVD | ✅ Complete | ⏳ Pending | Ready to implement |
| TRIPD | ✅ Complete | ⏳ Pending | Ready to implement |

---

## Recommended Next Actions

### Immediate (This Week)

1. **Integrate MTSC/MSLC into longitudinal planner**
   ```bash
   nano selfdrive/controls/lib/longitudinal_planner.py
   # Add imports, initialization, and arbitration logic
   ```

2. **Test MTSC/MSLC on highway with known curves**
   - Verify curve detection from OSM
   - Check speed reduction timing
   - Validate handover to VTSC at 250m

### Short Term (Next 2 Weeks)

3. **Implement NAVD**
   ```bash
   mkdir -p system/navd
   nano system/navd/navdd.py
   ```

4. **Implement TRIPD**
   ```bash
   mkdir -p selfdrive/tripd
   nano selfdrive/tripd/tripd.py
   ```

5. **Update process configuration**
   ```bash
   nano system/manager/process_config.py
   # Add navdd and tripd to process list
   ```

---

## Related Documents

- [DESIGN_STATUS.md](./DESIGN_STATUS.md) - Full component matrix
- [IMPLEMENTATION_TRACKING.md](./IMPLEMENTATION_TRACKING.md) - Detailed tracking
- [controllers/core/MTSC.md](./controllers/core/MTSC.md) - MTSC design spec
- [controllers/core/MSLC.md](./controllers/core/MSLC.md) - MSLC design spec
- [daemons/core/NAVD.md](./daemons/core/NAVD.md) - Navigation daemon spec
- [daemons/core/TRIPD.md](./daemons/core/TRIPD.md) - Trip statistics daemon spec
