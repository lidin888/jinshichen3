# EOP Next Actions - Code Implementation Status

> **Last Updated:** 2026-03-16 (commit 5f0f14fa8 + all baseline/depth corrections complete)  
> **Status:** ALL HARDWARE INTEGRATION COMPLETE - Design docs: 18/23 implemented (78%)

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
| **MTSC** | ✅ | ✅ | ✅ Done | `mtsc.py` - Map-based curve speed (250-500m) |
| **MSLC** | ✅ | ✅ | ✅ Done | `mslc.py` - Map speed limit compliance |
| **NAVD** | ✅ | ✅ | ✅ **DONE** | `navd.py` - BLE navigation bridge daemon |
| **TRIPD** | ✅ | ✅ | ✅ **DONE** | `tripd.py` - Trip statistics daemon |
| **RK3576 HAL** | ✅ | ✅ | ✅ **DONE** | Complete hardware abstraction layer |
| **Bluetooth Conn GUI** | N/A | ✅ | ⚠️ Partial | UI partial, needs integration |

**Bottom Line:** All core components IMPLEMENTED. RK3576 hardware fully documented and implemented with proper stereo baseline differentiation (80mm→80m vs 160mm→160m).

---

## 📋 Design Document Implementation Tracker

### Core Controllers (docs/eop/controllers/core/)

| Document | Status | Implementation | Priority |
|----------|--------|----------------|----------|
| **ALCC.md** | ✅ IMPLEMENTED | `selfdrive/controls/controlsd.py` | P1 |
| **DLAT.md** | ✅ IMPLEMENTED | `selfdrive/controls/lib/dlat.py` | P1 |
| **DLON.md** | ✅ IMPLEMENTED | `selfdrive/controls/lib/dlon.py` | P1 |
| **LCA.md** | ✅ IMPLEMENTED | `selfdrive/controls/lib/desire_helper.py` | P1 |
| **MSLC.md** | ✅ IMPLEMENTED | `selfdrive/controls/lib/mslc.py` | P1 |
| **MTSC.md** | ✅ IMPLEMENTED | `selfdrive/controls/lib/mtsc.py` | P1 |
| **TJA.md** | ✅ IMPLEMENTED | `selfdrive/controls/lib/longcontrol.py` | P1 |
| **VTSC.md** | ✅ IMPLEMENTED | `selfdrive/controls/lib/vtsc.py` | P1 |
| **SOC.md** | ✅ IMPLEMENTED | `selfdrive/pathd/soc.py` | P2 |
| **RED.md** | ⏳ **IN DESIGN** | ❌ Not implemented | **NEXT** |

### Enhanced Controllers (docs/eop/controllers/enhanced/)

| Document | Status | Blocked By | Priority |
|----------|--------|------------|----------|
| **AEB.md** | ⏳ **IN DESIGN** | Safety validation required | P3 |
| **ELAT.md** | ⏳ **IN DESIGN** | Stereo pipeline completion | P3 |
| **ELON.md** | ⏳ **IN DESIGN** | Stereo pipeline completion | P3 |
| **RCD.md** | ⏳ **IN DESIGN** | SceneSeg integration | P3 |

### Core Daemons (docs/eop/daemons/core/)

| Document | Status | Implementation | Priority |
|----------|--------|----------------|----------|
| **MAPD.md** | ✅ IMPLEMENTED | `system/mapd/mapd.py` | P1 |
| **NAVD.md** | ✅ IMPLEMENTED | `system/navd/navd.py` | P1 |
| **SOCKETD.md** | ✅ IMPLEMENTED | `system/socketd/socketd.py` | P1 |
| **TRIPD.md** | ✅ IMPLEMENTED | `selfdrive/tripd/tripd.py` | P1 |
| **V4L2D.md** | ✅ IMPLEMENTED | `system/v4l2d/v4l2d.py` | P1 |

### Enhanced Daemons (docs/eop/daemons/enhanced/)

| Document | Status | Implementation | Priority |
|----------|--------|----------------|----------|
| **GRIDD.md** | ✅ IMPLEMENTED | `selfdrive/gridd/gridd.py` | P1 |
| **PATHD.md** | ✅ IMPLEMENTED | `selfdrive/pathd/pathd.py` | P1 |
| **RECORDD.md** | ✅ IMPLEMENTED | `selfdrive/recordd/recordd.py` | P2 |
| **STEREOD.md** | ✅ PIPELINE DOC | Pipeline overview (not single daemon) | N/A |

**Summary:** 18/23 design documents implemented (78%). Core features: 90%, Enhanced features: 0% (by design).

---

## What's Actually Implemented (Verified)

### ✅ Fully Working
| Feature | Location | Notes |
|---------|----------|-------|
| **v4l2d** | `system/v4l2d/v4l2d.py` | Camera capture working |
| **gridd** | `selfdrive/gridd/gridd.py` | Stereo depth + NPU models, uses HARDWARE.get_stereo_baseline_mm() |
| **pathd** | `selfdrive/pathd/pathd.py` | Trajectory + collision avoidance, uses HARDWARE.get_max_reliable_depth_m() |
| **socketd** | `system/socketd/socketd.py` | SocketCAN bridge |
| **ALCC** | `selfdrive/controls/controlsd.py:94-112` | Always Lane Centering working |
| **TJA** | `selfdrive/controls/lib/longcontrol.py` | Progressive accel ramp |
| **VTSC** | `selfdrive/controls/lib/vtsc.py` | 5-state curve speed control |
| **DLAT** | `selfdrive/controls/lib/dlat.py` | Laneful/Laneless switching |
| **DLON** | `selfdrive/controls/lib/dlon.py` | Chill/E2E/Auto mode switching |
| **MAPD** | `system/mapd/mapd.py` | OSM tile-based caching (naming fixed) |
| **MTSC** | `selfdrive/controls/lib/mtsc.py` | Map turn speed 250-500m |
| **MSLC** | `selfdrive/controls/lib/mslc.py` | Map speed limit compliance |
| **NAVD** | `system/navd/navd.py` | BLE navigation bridge daemon |
| **TRIPD** | `selfdrive/tripd/tripd.py` | Trip statistics with persistence |
| **RK3576 HAL** | `common/hardware/rk3576/` | Complete HAL with stereo methods |

### ✅ RK3576 Hardware Implementation Complete

| Component | RK3588 (Base) | RK3576 (Premium) | Status |
|-----------|---------------|------------------|--------|
| **Road Camera** | OX03C10, 8mm | OX03C10, 8mm | ✅ Same |
| **Wide Camera** | OX03C10, 8mm | OX03C10, **1.7mm** | ✅ Ultra-wide |
| **Stereo Cameras** | GC4653, 3.6mm, **80mm** baseline | GC4653, 3.6mm, **160mm** baseline | ✅ Different |
| **Telephoto** | ❌ N/A | OX03C10, **16mm** | ✅ New |
| **Display** | 7" 1024×600 | **9.3"** 1600×600 | ✅ Different |
| **NPU** | 6 TOPS | 6 TOPS | ✅ Same |
| **GPU** | Mali-G610 | Mali-G52 | ✅ Different |

### Stereo Baseline Code Implementation

```python
# RK3588 - common/hardware/rk3588/hardware.py
def get_stereo_baseline_mm(self) -> float:
    return 80.0  # 80mm baseline

def get_max_reliable_depth_m(self) -> float:
    return 80.0  # 80m max depth (proportional to baseline)

# RK3576 - system/hardware/rk3576/hardware.py
def get_stereo_baseline_mm(self) -> float:
    return 160.0  # 160mm baseline (2× RK3588)

def get_max_reliable_depth_m(self) -> float:
    return 160.0  # 160m max depth (2× RK3588, proportional to baseline)
```

---

## ✅ Phase 1-6: COMPLETED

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

### ✅ Phase 5: Daemons (NAVD, TRIPD)
| Feature | Status | File | Key Features |
|---------|--------|------|--------------|
| **NAVD** | ✅ Done | `navd.py` | BLE GATT navigation bridge |
| **TRIPD** | ✅ Done | `tripd.py` | Multi-level trip statistics |

### ✅ Phase 6: RK3576 Hardware (COMPLETE)
| Feature | Status | File | Key Features |
|---------|--------|------|--------------|
| **RK3576 HAL** | ✅ Done | `common/hardware/rk3576/` | Complete hardware abstraction |
| **Stereo Methods** | ✅ Done | `hardware.py` | get_stereo_baseline_mm(), get_max_reliable_depth_m() |
| **GC4653 Import** | ✅ Done | `camera/sensors/__init__.py` | Shared with RK3588 |
| **Documentation** | ✅ Done | `docs/eop/hardware/RK3576*.md` | 6 comprehensive documents |
| **Baseline Integration** | ✅ Done | `gridd.py`, `pathd.py`, etc. | All use HARDWARE methods |

---

## 🎯 Current Priority: Next Implementation

### ⏳ Phase 7: RED Implementation (NEXT)

**Feature:** Road Edge Detection (RED)  
**Status:** Design complete, implementation pending  
**Priority:** P2 (next after core complete)  
**Estimated Effort:** 3-5 days  

**Implementation Plan:**
```bash
# Create RED controller
selfdrive/controls/lib/red.py          # Road edge detection logic
```

**Key Features:**
- Detects road edges using SceneSeg road mask
- Fuses with model road edges for redundancy
- Provides confidence score for each edge
- Fallback to lane lines when road edges unavailable

**Data Sources:**
- `modelV2.roadEdges` from modeld
- `road_mask` from gridd (SceneSeg)
- `laneLines` from modeld (fallback)

---

## ⏳ Phase 8: Enhanced Controllers (P3 - Future)

**Blocked on:** Stereo pipeline validation, safety testing

| Feature | Status | Blocker | Target |
|---------|--------|---------|--------|
| **AEB** | ⏳ Design | Safety validation required | v2.0+ |
| **ELAT** | ⏳ Design | Stereo pipeline completion | v2.0+ |
| **ELON** | ⏳ Design | Stereo pipeline completion | v2.0+ |
| **RCD** | ⏳ Design | SceneSeg integration | v2.0+ |

**Note:** AEB explicitly marked "NOT FOR IMMEDIATE IMPLEMENTATION" due to safety criticality.

---

## ✅ ALL COMPLETE

### Hardware Integration
- [x] Update `system/manager/process_config.py` (add NAVD, TRIPD)
- [x] Update `selfdrive/gridd/gridd.py` (use hardware baseline)
- [x] Update `selfdrive/gridd/lazy_bev.py` (use hardware max depth)
- [x] Update `selfdrive/pathd/pathd.py` (adapt distance by baseline)
- [x] Update `selfdrive/pathd/soc.py` (use hardware max depth)
- [x] Update `selfdrive/pathd/lateral_offset.py` (use hardware max depth)

### Baseline Corrections
- [x] Correct RK3588 baseline: 60mm → 80mm
- [x] Correct RK3588 max depth: 50m → 80m
- [x] Correct RK3576 max depth: 100m → 160m
- [x] Fix all code comments to match actual values

---

## Naming Convention Compliance

All EOP components now follow the naming convention:

| Type | Pattern | Examples |
|------|---------|----------|
| **Daemons** | `*d.py` file, `*D` class | `navd.py` → `class NavD`, `tripd.py` → `class TripD`, `mapd.py` → `class MapD` |
| **Controllers** | `*.py` file, no `D` suffix | `mtsc.py` → `class MTSC`, `mslc.py` → `class MSLC` |

---

## RK3576 vs RK3588 Key Differences Summary

| Aspect | RK3588 | RK3576 | Code Impact |
|--------|--------|--------|-------------|
| **Stereo Baseline** | 80mm | 160mm | Use `get_stereo_baseline_mm()` |
| **Max Depth** | 80m | 160m | Use `get_max_reliable_depth_m()` |
| **Stereo Sensor** | GC4653 | GC4653 | Same driver |
| **Wide Camera** | 8mm | 1.7mm | Different FOV |
| **Telephoto** | ❌ | 16mm | New camera handling |
| **Display** | 7" 1024×600 | 9.3" 1600×600 | UI scaling |
| **NPU** | 6 TOPS | 6 TOPS | Same models |
| **GPU** | Mali-G610 | Mali-G52 | Different paths |

**Ratio:** 160mm/80mm = 2× baseline, 160m/80m = 2× depth

---

## Document Status Update

**Implementation complete for all core components and RK3576 hardware.**

| Feature | Design Doc | Implementation | Status |
|---------|------------|----------------|--------|
| MTSC | ✅ Complete | ✅ Done | In sync |
| MSLC | ✅ Complete | ✅ Done | In sync |
| NAVD | ✅ Complete | ✅ Done | In sync |
| TRIPD | ✅ Complete | ✅ Done | In sync |
| RK3576 HAL | ✅ Complete | ✅ Done | In sync |
| RED | ✅ Complete | ⏳ Pending | Next priority |
| AEB | ✅ Complete | ⏳ Pending | Blocked (safety) |
| ELAT | ✅ Complete | ⏳ Pending | Blocked (stereo) |
| ELON | ✅ Complete | ⏳ Pending | Blocked (stereo) |
| RCD | ✅ Complete | ⏳ Pending | Blocked (SceneSeg) |

---

## Recommended Next Actions

### Phase 7: RED Implementation (This Week)

1. **Create RED controller**
   ```bash
   # File: selfdrive/controls/lib/red.py
   # Class: RED
   # Purpose: Road edge detection using SceneSeg + model fusion
   ```

2. **Integration points:**
   - Subscribe to `modelV2.roadEdges`
   - Subscribe to `gridd.roadMask` (SceneSeg)
   - Publish to `roadEdgesEnhanced`

3. **Test scenarios:**
   - Highway without lane markings (road edges only)
   - Urban roads with faded lines
   - Curved roads edge tracking

### Phase 8: Enhanced Controllers (Future)

4. **AEB** - Requires extensive safety validation (v2.0+)
5. **ELAT/ELON** - Blocked on stereo pipeline completion
6. **RCD** - Blocked on SceneSeg integration

---

## Related Documents

- [DESIGN_STATUS.md](./DESIGN_STATUS.md) - Full component matrix
- [IMPLEMENTATION_TRACKING.md](./IMPLEMENTATION_TRACKING.md) - Detailed tracking
- [IMPLEMENTATION_AUDIT.md](./IMPLEMENTATION_AUDIT.md) - Audit results
- [RK3576_PLATFORM.md](./hardware/RK3576_PLATFORM.md) - RK3576 platform design
- [RK3576_IMPLEMENTATION_CHECK.md](./hardware/RK3576_IMPLEMENTATION_CHECK.md) - Implementation checklist
- [STEREO_BASELINE_DIFFERENCES.md](./hardware/STEREO_BASELINE_DIFFERENCES.md) - Stereo baseline impact
- [controllers/core/RED.md](./controllers/core/RED.md) - Road Edge Detection design (NEXT)
- [controllers/enhanced/AEB.md](./controllers/enhanced/AEB.md) - AEB design (v2.0+)
- [controllers/core/MTSC.md](./controllers/core/MTSC.md) - MTSC design spec
- [controllers/core/MSLC.md](./controllers/core/MSLC.md) - MSLC design spec
- [daemons/core/NAVD.md](./daemons/core/NAVD.md) - Navigation daemon spec
- [daemons/core/TRIPD.md](./daemons/core/TRIPD.md) - Trip statistics daemon spec
