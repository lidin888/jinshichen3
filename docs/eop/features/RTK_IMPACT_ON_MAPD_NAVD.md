# RTK GPS Impact on MAPD and NAVD

> **Date:** 2026-03-17  
> **Scope:** Analysis of ZED-F9P RTK (2cm accuracy) impact on MAPD and NAVD  
> **Status:** Design Impact Assessment

---

## Executive Summary

RTK GPS significantly improves MAPD and NAVD accuracy, enabling **lane-level map matching** and **sub-meter navigation validation**. However, it requires parameter adjustments and introduces new capabilities for HD map integration.

| Aspect | Standard GPS (NEO-M8U) | RTK GPS (ZED-F9P) | Impact |
|--------|------------------------|-------------------|--------|
| **Position Accuracy** | ~1.5m (10m max for MAPD) | **~0.02m** | ✅ 75× better |
| **Map Matching** | Road-level (~5m) | **Lane-level (~0.3m)** | ✅ Precise matching |
| **Navigation Validation** | 50m threshold | **2m threshold** | ✅ Tighter validation |
| **Speed Limit Zone** | May mismatch adjacent roads | **Precise lane matching** | ✅ Correct limits |
| **HD Map Ready** | ❌ No | **✅ Yes** | Future-proof |

---

## 1. MAPD Impact Analysis

### 1.1 Current MAPD GPS Usage

```python
# From mapd.py - Current GPS accuracy check
def update_position(self):
    gps = self.sm['gpsLocationExternal']
    if gps.accuracy < 10:  # Require <10m accuracy
        self.current_position = {
            'lat': gps.latitude,
            'lon': gps.longitude,
            'bearing': gps.bearingDeg
        }
```

### 1.2 RTK Improvements for MAPD

| Feature | Standard GPS | RTK GPS | Benefit |
|---------|--------------|---------|---------|
| **Position Validation** | `< 10m` accuracy required | **`< 0.1m` accuracy** | ✅ Near-perfect positions |
| **Geohash Precision** | 7 chars (~150m) | **8-9 chars (~20m)** | ✅ Precise tile matching |
| **Road Matching** | May pick wrong parallel road | **Lane-accurate matching** | ✅ Correct curvature/speeds |
| **Cache Hit Rate** | ~85% (position drift) | **~99%** | ✅ Less OSM queries |
| **Tunnel Behavior** | Lost after 30s (UDR) | **Lost immediately** | ⚠️ Vision backup needed |

### 1.3 OSM Query Accuracy

```
Standard GPS (1.5m accuracy):
┌─────────────────────────────────────────────────────────────┐
│  Road A (Highway)                                           │
│  ═══════════════════════════════════════════════════════    │
│       ↑ GPS position (±1.5m)                                │
│       │ May match Road A or Road B                          │
│  ───────────────────────────────────────────────────────    │
│  Road B (Service Road)                                      │
│       ↑ Wrong match = wrong speed limit                     │
└─────────────────────────────────────────────────────────────┘

RTK GPS (0.02m accuracy):
┌─────────────────────────────────────────────────────────────┐
│  Road A (Highway)                                           │
│  ═══════════════════════════════════════════════════════    │
│       ↑ GPS position (±0.02m)                               │
│       │ Unambiguously on Road A                             │
│  ───────────────────────────────────────────────────────    │
│  Road B (Service Road)                                      │
│                                                             │
│       Correct match = correct speed limit                   │
└─────────────────────────────────────────────────────────────┘
```

### 1.4 Recommended MAPD Updates for RTK

```python
# Updated mapd.py for RTK support

class MapD:
    def __init__(self):
        # ... existing init ...
        
        # RTK-aware accuracy thresholds
        self.rtk_accuracy_threshold = 0.1  # 10cm for RTK fixed
        self.standard_accuracy_threshold = 10.0  # 10m fallback
        
    def update_position(self):
        """Update position with RTK-aware validation."""
        gps = self.sm['gpsLocationExternal']
        
        # Check if RTK is active (accuracy < 0.1m indicates RTK fixed)
        is_rtk = gps.accuracy < 0.1 and gps.hasRtk
        
        if is_rtk:
            # RTK mode: ultra-strict accuracy
            if gps.accuracy < self.rtk_accuracy_threshold:
                self.current_position = {
                    'lat': gps.latitude,
                    'lon': gps.longitude,
                    'bearing': gps.bearingDeg,
                    'accuracy': gps.accuracy,
                    'rtk_fixed': True
                }
                return True
        else:
            # Standard mode: fallback to 10m threshold
            if gps.accuracy < self.standard_accuracy_threshold:
                self.current_position = {
                    'lat': gps.latitude,
                    'lon': gps.longitude,
                    'bearing': gps.bearingDeg,
                    'accuracy': gps.accuracy,
                    'rtk_fixed': False
                }
                return True
        
        return False
```

### 1.5 Enhanced Geohash Precision

```python
# Higher precision geohash for RTK

def get_cache_geohash(lat, lon, is_rtk=False):
    """
    Get geohash for caching with RTK-aware precision.
    
    Standard: 7 chars = ~150m × 150m cell
    RTK: 8-9 chars = ~20m × 20m cell ( lane-level)
    """
    if is_rtk:
        # 8 chars = ~20m precision for lane-level matching
        return encode_geohash(lat, lon, precision=8)
    else:
        # 7 chars = ~150m precision for road-level
        return encode_geohash(lat, lon, precision=7)
```

---

## 2. NAVD Impact Analysis

### 2.1 Current NAVD GPS Usage

```python
# From navd.py - Position validation
def validate_position(self):
    """Cross-check phone GPS with vehicle GPS."""
    vehicle_gps = self.sm['gpsLocationExternal']
    route_start = self.current_route.waypoints[0]
    
    distance = haversine_distance(
        vehicle_gps.latitude, vehicle_gps.longitude,
        route_start['lat'], route_start['lon']
    )
    
    # Allow 50m deviation (parking lot, etc.)
    return distance < 50.0
```

### 2.2 RTK Improvements for NAVD

| Feature | Standard GPS | RTK GPS | Benefit |
|---------|--------------|---------|---------|
| **Route Validation** | 50m threshold | **2m threshold** | ✅ Confident start validation |
| **Lane Guidance** | Road-level only | **Lane-level guidance** | ✅ "Keep left for exit" |
| **Off-route Detection** | ~30m lag | **Immediate (<1m)** | ✅ Faster re-routing |
| **Phone vs Car GPS** | May disagree by 5m | **Sub-meter agreement** | ✅ Consistent navigation |
| **HD Maps** | Not usable | **Ready for HD maps** | ✅ Future integration |

### 2.3 Enhanced Route Validation

```
Standard GPS (50m threshold):
┌─────────────────────────────────────────────────────────────┐
│  Highway Exit Ramp                                          │
│                                                             │
│  ═══════════════════════════════════════════════════════    │
│                    ↑                                        │
│              Vehicle position                               │
│              (±50m validation zone)                         │
│                                                             │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━    │
│  Service Road                                               │
│       ↑                                                     │
│   Also in validation zone                                   │
│   → False positive (thinks we're on service road)           │
└─────────────────────────────────────────────────────────────┘

RTK GPS (2m threshold):
┌─────────────────────────────────────────────────────────────┐
│  Highway Exit Ramp                                          │
│  ═══════════════════════════════════════════════════════    │
│       ↑                                                     │
│   Vehicle position (±2m validation zone)                    │
│                                                             │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━    │
│  Service Road                                               │
│                                                             │
│  Unambiguously on highway                                   │
│  → Correct route following                                  │
└─────────────────────────────────────────────────────────────┘
```

### 2.4 Recommended NAVD Updates for RTK

```python
# Updated navd.py for RTK support

class NavD:
    def __init__(self):
        # ... existing init ...
        
        # RTK-aware validation thresholds
        self.rtk_validation_threshold = 2.0  # 2m for RTK
        self.standard_validation_threshold = 50.0  # 50m fallback
        
    def validate_position(self):
        """
        Cross-check phone GPS with vehicle GPS.
        Uses tighter thresholds when RTK is available.
        """
        if self.current_route is None:
            return False
            
        vehicle_gps = self.sm['gpsLocationExternal']
        
        # Determine validation threshold based on GPS quality
        if vehicle_gps.accuracy < 0.1 and vehicle_gps.hasRtk:
            threshold = self.rtk_validation_threshold  # 2m
            is_rtk = True
        else:
            threshold = self.standard_validation_threshold  # 50m
            is_rtk = False
        
        # Check vehicle position against route
        route_start = self.current_route.waypoints[0]
        distance = haversine_distance(
            vehicle_gps.latitude, vehicle_gps.longitude,
            route_start['lat'], route_start['lon']
        )
        
        is_valid = distance < threshold
        
        # Publish validation status for UI
        self.publish_validation_status(is_valid, distance, is_rtk)
        
        return is_valid
        
    def get_lane_guidance(self):
        """
        Provide lane-level guidance when RTK is available.
        
        NEW with RTK: Can specify exact lane for maneuvers.
        """
        if not self.has_rtk():
            return None  # Standard guidance only
            
        # With RTK, can provide lane-specific instructions
        upcoming_maneuver = self.get_upcoming_maneuver()
        if upcoming_maneuver and upcoming_maneuver.distance < 500:
            return {
                'type': 'lane_guidance',
                'instruction': 'Keep left for exit',
                'target_lane': upcoming_maneuver.exit_lane,
                'confidence': 'high'  # RTK enables high confidence
            }
```

---

## 3. Cross-System Benefits

### 3.1 MTSC + RTK = Precise Curve Speed

```
Without RTK:
- Position uncertainty: ±5m
- May query wrong road's curvature
- Conservative speed targets (safety margin)

With RTK:
- Position uncertainty: ±0.02m
- Exact road segment identified
- Optimal speed targets for actual curve
```

### 3.2 MSLC + RTK = Correct Speed Limits

```
Without RTK:
- Adjacent road speed limit may be used
- Highway vs service road confusion
- Incorrect speed limit compliance

With RTK:
- Exact lane position known
- Correct speed limit zone identified
- Precise compliance
```

### 3.3 NAVD + MAPD + RTK = Seamless Navigation

```
NAVD provides route waypoints
        ↓
MAPD queries OSM with RTK-precise position
        ↓
Exact curvature and speed limits for route
        ↓
MTSC/MSLC optimize driving profile
```

---

## 4. New Capabilities Enabled by RTK

### 4.1 HD Map Integration (Future)

With RTK accuracy, EOP can use HD maps:

| Feature | Requirement | RTK Ready? |
|---------|-------------|------------|
| Lane-level routing | 0.5m accuracy | ✅ Yes |
| Lane boundary geometry | 0.1m accuracy | ✅ Yes |
| Precise exit ramps | 0.3m accuracy | ✅ Yes |
| Road elevation profile | 0.5m accuracy | ✅ Yes |

### 4.2 Lane-Keeping Assist Enhancement

```python
# Future: RTK + HD map for lane-keeping

class HDMapLaneKeeping:
    def __init__(self):
        self.rtk_gps = RTKGPS()
        self.hd_map = HDMapClient()
        
    def get_lane_center(self):
        """Get precise lane center from HD map using RTK position."""
        position = self.rtk_gps.get_position()  # ±2cm
        lane = self.hd_map.get_lane_at_position(position)
        return lane.center_line
```

### 4.3 Geofencing Accuracy

| Application | Standard GPS | RTK GPS |
|-------------|--------------|---------|
| School zone detection | ±50m (may miss) | **±2m (precise)** |
| Tunnel entry warning | ±30m (early/late) | **±2m (exact)** |
| Construction zone | ±20m overlap | **±2m boundary** |
| Parking spot guidance | Not possible | **±10cm feasible** |

---

## 5. Parameter Updates Required

### 5.1 MAPD Parameters

```cpp
// common/params_keys.h

// Existing
{"EOPMapdEnabled", {PERSISTENT, BOOL, "0"}},
{"EOPMapdCacheSize", {PERSISTENT, INT, "1000"}},

// NEW: RTK-aware parameters
{"EOPMapdRtkPrecision", {PERSISTENT, BOOL, "1"}},     // Use high-precision geohash
{"EOPMapdAccuracyThresholdRtk", {PERSISTENT, FLOAT, "0.1"}},  // 10cm
{"EOPMapdAccuracyThresholdStandard", {PERSISTENT, FLOAT, "10.0"}},  // 10m fallback
```

### 5.2 NAVD Parameters

```cpp
// common/params_keys.h

// Existing
{"EOPNavEnabled", {PERSISTENT, BOOL, "0"}},
{"EOPNavSource", {PERSISTENT, STRING, "None"}},

// NEW: RTK validation
{"EOPNavRtkValidation", {PERSISTENT, BOOL, "1"}},     // Tighter validation with RTK
{"EOPNavValidationThresholdRtk", {PERSISTENT, FLOAT, "2.0"}},    // 2m
{"EOPNavValidationThresholdStandard", {PERSISTENT, FLOAT, "50.0"}},  // 50m fallback
{"EOPNavLaneGuidance", {PERSISTENT, BOOL, "1"}},      // Lane-level guidance when RTK available
```

### 5.3 GPS Message Update

```python
# cereal/log.capnp - Add RTK fields to gpsLocation

struct GpsLocationData {
  # ... existing fields ...
  
  # NEW: RTK-specific fields
  hasRtk @15 :Bool;           # RTK correction active
  rtkMode @16 :Text;         # "none", "float", "fixed"
  baseStationId @17 :Text;   # NTRIP mountpoint
  correctionAge @18 :Float32; # Age of RTCM corrections (seconds)
  
  # Enhanced accuracy for RTK
  accuracy @4 :Float32;      # Now can be <0.1m with RTK
}
```

---

## 6. Implementation Recommendations

### 6.1 Phase 1: Basic RTK Support (Immediate)

- [ ] Update MAPD accuracy threshold logic (dual threshold)
- [ ] Update NAVD validation threshold logic
- [ ] Add RTK status fields to cereal messages
- [ ] Test with ZED-F9P + EC25 NTRIP

### 6.2 Phase 2: Enhanced Features (Future)

- [ ] Lane-level geohash caching (8-9 char precision)
- [ ] Lane guidance in NAVD
- [ ] HD map integration preparation
- [ ] Geofencing applications

### 6.3 Fallback Strategy

```python
# Always maintain fallback for RTK loss

class RTKAwareDaemon:
    def process_position(self, gps):
        if gps.hasRtk and gps.accuracy < 0.1:
            # RTK mode: use tight thresholds
            self.use_rtk_mode()
        else:
            # Fallback to standard GPS
            self.use_standard_mode()
            
    def use_rtk_mode(self):
        self.map_matching_threshold = 0.5  # meters
        self.navigation_threshold = 2.0    # meters
        self.geohash_precision = 8         # chars
        
    def use_standard_mode(self):
        self.map_matching_threshold = 10.0  # meters
        self.navigation_threshold = 50.0    # meters
        self.geohash_precision = 7          # chars
```

---

## 7. Summary

| System | RTK Impact | Action Required |
|--------|------------|-----------------|
| **MAPD** | Major | Update accuracy thresholds, geohash precision, caching |
| **NAVD** | Major | Update validation thresholds, add lane guidance |
| **MTSC** | Indirect | Benefits from better MAPD data |
| **MSLC** | Indirect | Benefits from better MAPD data |

### Key Takeaways

1. **MAPD**: RTK enables lane-level map matching → correct speed limits and curvature
2. **NAVD**: RTK enables 2m validation threshold → confident navigation start
3. **Both**: Need dual-threshold logic (RTK vs standard fallback)
4. **Future**: RTK enables HD map integration

### Files to Update

| File | Changes |
|------|---------|
| `system/mapd/mapd.py` | RTK-aware accuracy thresholds, geohash precision |
| `system/navd/navd.py` | RTK validation thresholds, lane guidance |
| `cereal/log.capnp` | Add RTK fields to gpsLocation |
| `common/params_keys.h` | Add RTK parameters |
