# EOP Next Actions - Code Implementation Status

> **Last Updated:** 2026-03-16 (commit a7332b32 + Core Controllers + MAPD implementation)  
> **Reality Check:** Parameters/UI defined → Controllers NOT IMPLEMENTED

---

## ⚠️ CRITICAL FINDING: Documentation ≠ Implementation

| Component | Parameters | UI Toggle | Controller Code | Status |
|-----------|------------|-----------|-----------------|--------|
| **ALCC** | ✅ | ✅ | ✅ Done | Working (controlsd.py) |
| **TJA** | ✅ | ✅ | ✅ Done | Progressive accel ramp in longcontrol.py |
| **VTSC** | ✅ | ✅ | ✅ Done | Full implementation + longitudinal_planner integration |
| **LCA** | ✅ | ✅ | ✅ Done | Nudgeless mode + delay timer in desire_helper.py |
| **DLAT** | ✅ | ✅ | ✅ Done | Full implementation in dlat.py + controlsd integration |
| **DLON** | ✅ | ✅ | ✅ Done | Full implementation in dlon.py + longitudinal_planner integration |
| **MAPD** | ✅ | ✅ | ✅ Done | Tile-based OSM pre-loading with cache |
| **MTSC** | ✅ | ✅ | ❌ NONE | Ready to implement (MAPD done) |
| **MSLC** | ✅ | ⬜ | ❌ NONE | Ready to implement (MAPD done) |
| **NAVD** | ✅ | ✅ | ❌ NONE | Ready to implement |
| **TRIPD** | ✅ | ✅ | ❌ NONE | Ready to implement |
| **Bluetooth Conn GUI** | N/A | ✅ | ⚠️ Partial | UI partial, needs integration |

**Bottom Line:** Core controllers (TJA, VTSC, LCA, DLAT, DLON) and MAPD are now **IMPLEMENTED**. Remaining: MTSC, MSLC, NAVD, TRIPD.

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
| **EOP Panel** | `selfdrive/ui/qt/offroad/eop_panel.cc` | All toggles defined, some controllers still pending |

### ❌ NOT Yet Implemented
| Feature | Target Location | Status |
|---------|-----------------|--------|
| **MTSC** | `selfdrive/controls/lib/mtsc.py` | 🏗️ Ready to implement (MAPD done) |
| **MSLC** | `selfdrive/controls/lib/mslc.py` | 🏗️ Ready to implement (MAPD done) |
| **NAVD** | `system/navd/navd.py` | 🏗️ Ready to implement |
| **TRIPD** | `selfdrive/tripd/tripd.py` | 🏗️ Ready to implement |

---

## ✅ Phase 1-2: COMPLETED (All Core Controllers Implemented)

The following features have been **IMPLEMENTED**:

| Feature | Status | File | Key Features |
|---------|--------|------|--------------|
| **TJA** | ✅ Done | `longcontrol.py` | Progressive accel ramp 0.25→1.2 m/s² |
| **VTSC** | ✅ Done | `vtsc.py` | 5-state state machine, curve slowing |
| **LCA** | ✅ Done | `desire_helper.py` | Nudgeless mode, delay timer |
| **DLAT** | ✅ Done | `dlat.py` | Laneful/Laneless/Auto with hysteresis |
| **DLON** | ✅ Done | `dlon.py` | Chill/E2E/Auto, 4 Kalman filters |
| **MAPD** | ✅ Done | `system/mapd/` | Tile-based OSM pre-loading |

---

## ✅ Phase 3: COMPLETED (MAPD Implemented)

### P3.1 MAPD - ✅ IMPLEMENTED
**Status:** Full implementation complete  
**New Directory:** `system/mapd/` (4 files, ~800 lines)

**Files Created:**
| File | Purpose | Lines |
|------|---------|-------|
| `mapdd.py` | Main daemon with tile-based pre-loading | ~280 |
| `geohash_cache.py` | SQLite cache with geohash spatial indexing | ~320 |
| `osm_client.py` | Overpass API client with rate limiting | ~200 |
| `curvature_calc.py` | Road curvature from OSM nodes | ~180 |

**Key Design Decisions:**
- **Tile-based pre-loading**: 2km x 2km tiles instead of radius queries
- **Aggressive caching**: 30-day cache lifetime, geohash-indexed
- **Rate limiting**: Max 1 query per 5 seconds to avoid Overpass limits
- **Background fetching**: Non-blocking tile fetches in separate thread
- **Dual-table storage**: Separate roads table for large JSON data

**Proven Approach:**
- Uses same pattern as sunnypilot MapD and FrogPilot Speed Limit Filler
- Minimizes API calls through tile-based queries
- Enables offline operation through aggressive caching

See [MAPD.md](./daemons/core/MAPD.md) for full design spec.

---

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

### ⏳ PENDING

| Priority | Feature | Status | Effort | Impact | Blocked By |
|----------|---------|--------|--------|--------|------------|
| **P1** | MTSC | 🏗️ Ready | 1 day | High | Nothing (MAPD done) |
| **P1** | MSLC | 🏗️ Ready | 1 day | High | Nothing (MAPD done) |
| **P2** | NAVD | 🏗️ Ready | 3 days | Medium | Nothing |
| **P2** | TRIPD | 🏗️ Ready | 2 days | Low | Nothing |
| **P3** | Bluetooth Conn GUI | 🏗️ Ready | 2 days | Low | Nothing |

---

## File Creation Checklist

### ✅ Week 1 - COMPLETED
- [x] Modify `selfdrive/controls/lib/longcontrol.py` (TJA)
- [x] Create `selfdrive/controls/lib/vtsc.py`
- [x] Modify `selfdrive/controls/lib/longitudinal_planner.py` (integrate VTSC)

### ✅ Week 2 - COMPLETED
- [x] Modify `selfdrive/controls/lib/desire_helper.py` (LCA enhancements)
- [x] Modify `selfdrive/pathd/lane_change.py` (LCA gap evaluation)
- [x] Create `selfdrive/controls/lib/dlat.py`
- [x] Modify `selfdrive/controls/controlsd.py` (integrate DLAT)
- [x] Update `cereal/log.capnp` (DLAT fields)

### ✅ Week 3 - COMPLETED
- [x] Create `selfdrive/controls/lib/dlon.py`
- [x] Modify `selfdrive/controls/lib/longitudinal_planner.py` (integrate DLON)
- [x] Update `cereal/log.capnp` (DLON fields)

### ✅ Week 4 - MAPD COMPLETED
- [x] Create `system/mapd/` directory and files
  - [x] `mapdd.py` - Main daemon with tile-based pre-loading
  - [x] `geohash_cache.py` - SQLite cache with geohash indexing
  - [x] `osm_client.py` - Overpass API client with rate limiting
  - [x] `curvature_calc.py` - Road curvature calculation
- [x] Update `cereal/log.capnp` (mapData fields)

### Next Priority
- [ ] Create `selfdrive/controls/lib/mtsc.py` (MTSC - Map Turn Speed Control)
- [ ] Create `selfdrive/controls/lib/mslc.py` (MSLC - Map Speed Limit Control)
- [ ] Modify `selfdrive/controls/lib/longitudinal_planner.py` (integrate MTSC/MSLC)
- [ ] Create `system/navd/` directory and files
- [ ] Create `selfdrive/tripd/` directory and files
- [ ] Modify `selfdrive/ui/qt/network/bluetooth_panel.cc` (Bluetooth connection GUI)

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
- [daemons/core/TRIPD.md](./daemons/core/TRIPD.md) - Trip statistics daemon spec
- [daemons/core/BLUETOOTH_CONNECTION.md](./daemons/core/BLUETOOTH_CONNECTION.md) - Bluetooth pairing GUI spec
