# Design Document: MAPD (Map Daemon)

> **Daemon Type:** System Service (background)  
> **Feature Category:** Core Vision (works without stereo)  
> **Complexity:** High  
> **Reference Implementation:**
> - FrogPilot `frogpilot/system/speed_limit_filler.py` (Overpass API integration)
> - FrogPilot `frogpilot/controls/lib/speed_limit_controller.py` (Mapbox integration)
> **EOP Integration:** `system/mapd/mapd.py`

---

## 1. Objective

MAPD provides long-range geometric context to the ADAS pipeline by processing OpenStreetMap (OSM) data. It enables proactive strategic planning for curves, speed limits, and exits beyond the visual horizon (250-500m range).

**Key Outputs:**
- Road curvature data (for MTSC)
- Speed limit information
- Road name/geometry
- Upcoming turn/exits

---

## 2. Why MAPD is Core Vision

| Requirement | MAPD Needs |
|-------------|-----------|
| **Cameras** | ❌ No - GPS based |
| **GPS** | ✅ Yes - Required |
| **Stereo** | ❌ No - Works with GPS only |
| **Internet** | ⚠️ Optional - Cached data works offline |

**Conclusion:** MAPD is a Core Vision feature - works with GPS alone.

**RTK GPS Enhancement:** With ZED-F9P RTK (~2cm accuracy), MAPD achieves lane-level map matching. See [RTK impact analysis](../../features/RTK_IMPACT_ON_MAPD_NAVD.md) for details.

---

## 3. Reference Implementation Analysis

### 3.1 FrogPilot Speed Limit Filler

**File:** `frogpilot/system/speed_limit_filler.py` (413 lines)

**Key Features:**
- **Overpass API integration:** Queries OSM for speed limit data
- **Offline caching:** Stores speed limits locally
- **Crowd-sourced validation:** Users can flag incorrect limits
- **Background processing:** Updates when parked on WiFi

**OSM Query:**
```python
query = (
  f"[out:json][timeout:90][maxsize:...];"
  f"way({min_lat},{min_lon},{max_lat},{max_lon})"
  "[highway~'^(motorway|primary|secondary|tertiary|residential|...)$'];"
  "out geom qt;"
)
```

**Pros:**
- ✅ Comprehensive OSM integration
- ✅ Offline capability
- ✅ Crowd-sourced validation
- ✅ Rate limiting handling

**Cons:**
- ❌ Speed limits only - no curvature
- ❌ Complex caching logic
- ❌ Heavy API usage

### 3.2 FrogPilot Speed Limit Controller

**File:** `frogpilot/controls/lib/speed_limit_controller.py` (335 lines)

**Key Features:**
- **Multi-source fusion:** Dashboard, OSM, Mapbox
- **Priority system:** User-configurable source priority
- **Mapbox filler:** Fallback when OSM data unavailable
- **Speed offset profiles:** Different offsets per speed range

**Mapbox API:**
```python
url = (
  f"{self.mapbox_host}/matching/v5/mapbox/driving/"
  f"{current_longitude},{current_latitude};"
  f"{future_longitude},{future_latitude}.json"
)
params = {
  "annotations": "maxspeed,distance",
  "geometries": "polyline6",
}
```

**Pros:**
- ✅ Multiple data sources
- ✅ User-configurable priorities
- ✅ Smooth transitions
- ✅ Confirmation dialogs

**Cons:**
- ❌ Requires API keys
- ❌ Rate limits
- ❌ No curvature data

### 3.3 Comparison Summary

| Feature | Speed Limit Filler | Speed Limit Controller | **EOP MAPD** |
|---------|-------------------|----------------------|--------------|
| **Data source** | OSM (Overpass) | OSM + Mapbox | **OSM (primary)** |
| **Offline** | ✅ Yes | ⚠️ Partial | ✅ Yes (cached) |
| **Curvature** | ❌ No | ❌ No | ✅ Yes |
| **Speed limits** | ✅ Yes | ✅ Yes | ✅ Yes |
| **API keys** | ❌ No | ✅ Required | ❌ No (OSM) |

---

## 4. EOP MAPD Design

### 4.1 Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                       MAPD ARCHITECTURE                         │
└─────────────────────────────────────────────────────────────────┘

Data Sources:
┌───────────┐     ┌───────────┐     ┌───────────┐
│   OSM     │     │  NAVD     │     │  Cached   │
│ Overpass  │     │  Route    │     │  Local    │
│   API     │     │  Data     │     │  DB       │
└─────┬─────┘     └─────┬─────┘     └─────┬─────┘
      │                 │                 │
      └─────────────────┼─────────────────┘
                        ▼
              ┌──────────────────┐
              │    MAPD Core     │
              │   (mapd.py)      │
              └────────┬─────────┘
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
  ┌──────────┐  ┌──────────┐  ┌──────────┐
  │ Curvature│  │  Speed   │  │  Road    │
  │  Data    │  │  Limits  │  │  Geometry│
  └────┬─────┘  └────┬─────┘  └────┬─────┘
       │             │             │
       └─────────────┴─────────────┘
                     ▼
              ┌──────────────┐
              │  mapData msg │
              └──────┬───────┘
                     │
        ┌────────────┼────────────┐
        ▼            ▼            ▼
   ┌────────┐   ┌────────┐   ┌────────┐
   │  MTSC  │   │  SLC   │   │  NAV   │
   │(curves)│   │(speed) │   │ (ui)   │
   └────────┘   └────────┘   └────────┘
```

### 4.2 OSM Data Retrieval

**Overpass API Query for Curvature:**
```python
def query_osm_curvature(lat, lon, radius=500):
    """
    Query OSM for road geometry to calculate curvature.
    
    Returns nodes with lat/lon for curvature calculation.
    """
    query = f"""
    [out:json][timeout:30];
    way(around:{radius},{lat},{lon})
      [highway~"^(motorway|trunk|primary|secondary|tertiary)$"];
    out geom;
    """
    
    response = requests.post(OVERPASS_URL, data=query)
    return parse_road_geometry(response.json())
```

**Curvature Calculation from OSM Nodes:**
```python
def calculate_curvature_from_nodes(nodes):
    """
    Calculate curvature from OSM node sequence.
    
    Args:
        nodes: List of (lat, lon) tuples
        
    Returns:
        List of (distance, curvature) tuples
    """
    curvatures = []
    
    for i in range(1, len(nodes) - 1):
        p1 = nodes[i - 1]
        p2 = nodes[i]
        p3 = nodes[i + 1]
        
        # Calculate radius using three points
        a = haversine_distance(p2, p3)
        b = haversine_distance(p1, p3)
        c = haversine_distance(p1, p2)
        
        # Triangle area
        s = (a + b + c) / 2
        area = sqrt(s * (s - a) * (s - b) * (s - c))
        
        if area > 0:
            radius = (a * b * c) / (4 * area)
            curvature = 1.0 / radius
        else:
            curvature = 0
            
        distance = cumulative_distance(nodes[:i+1])
        curvatures.append((distance, curvature))
        
    return curvatures
```

### 4.3 Caching Strategy

**Offline Database:**
```python
class OSMCache:
    """
    Local cache for OSM data to enable offline operation.
    """
    
    def __init__(self):
        self.db_path = "/data/media/0/osm/mapd.db"
        
    def store(self, lat, lon, data):
        """Store OSM data for location."""
        # Use geohash for efficient spatial queries
        geohash = encode_geohash(lat, lon, precision=7)
        
        # Store with timestamp
        timestamp = time.time()
        # ... database insert
        
    def query(self, lat, lon, radius=500):
        """Query cached data near location."""
        geohash = encode_geohash(lat, lon, precision=7)
        
        # Query neighboring geohash cells
        # ... database query
        
    def is_fresh(self, timestamp, max_age=30*86400):
        """Check if data is fresh (default 30 days)."""
        return (time.time() - timestamp) < max_age
```

### 4.4 Class Structure

```python
# system/mapd/mapd.py

import numpy as np
from openpilot.common.realtime import Ratekeeper
from openpilot.common.params import Params

OSM_OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OSM_CACHE_DB = "/data/media/0/osm/mapd.db"


class MapD:
    """
    Map Daemon - provides OSM-based road geometry and speed limits.
    
    Publishes mapData cereal messages for MTSC, speed limit control, etc.
    """
    
    def __init__(self):
        self.pm = messaging.PubMaster(['mapData'])
        self.sm = messaging.SubMaster(['gpsLocationExternal', 'navRoute'])
        
        self.params = Params()
        self.enabled = self.params.get_bool("EOPMapdEnabled")
        
        # OSM cache
        self.cache = OSMCache(OSM_CACHE_DB)
        
        # Current state
        self.current_position = None
        self.current_route = None
        self.upcoming_curves = []
        self.current_speed_limit = 0
        self.next_speed_limit = 0
        self.next_speed_limit_distance = 0
        
    def update_position(self):
        """Update current position from GPS."""
        gps = self.sm['gpsLocationExternal']
        if gps.accuracy < 10:  # Require <10m accuracy
            self.current_position = {
                'lat': gps.latitude,
                'lon': gps.longitude,
                'bearing': gps.bearingDeg
            }
            return True
        return False
        
    def update_route(self):
        """Update route from NAVD."""
        if self.sm.updated['navRoute']:
            nav = self.sm['navRoute']
            self.current_route = nav.waypoints
            return True
        return False
        
    def query_upcoming_curvature(self, lookahead=500):
        """
        Query upcoming road curvature from OSM.
        
        Args:
            lookahead: Distance to look ahead (meters)
            
        Returns:
            List of (distance, curvature) tuples
        """
        if not self.current_position:
            return []
            
        lat = self.current_position['lat']
        lon = self.current_position['lon']
        
        # Try cache first
        cached = self.cache.query(lat, lon, radius=lookahead)
        if cached and self.cache.is_fresh(cached['timestamp']):
            return cached['curvature']
            
        # Query OSM Overpass API
        try:
            osm_data = query_osm_overpass(lat, lon, radius=lookahead)
            curvature = calculate_curvature_from_osm(osm_data)
            
            # Cache result
            self.cache.store(lat, lon, {'curvature': curvature})
            
            return curvature
        except Exception as e:
            print(f"OSM query failed: {e}")
            return []
            
    def query_speed_limits(self):
        """
        Query speed limits from OSM.
        
        Returns:
            (current_limit, next_limit, distance_to_next) tuple
        """
        if not self.current_position:
            return 0, 0, 0
            
        # Try cache first
        lat = self.current_position['lat']
        lon = self.current_position['lon']
        
        cached = self.cache.query(lat, lon)
        if cached and 'speed_limit' in cached:
            return (cached['speed_limit'], 
                   cached.get('next_speed_limit', 0),
                   cached.get('next_speed_limit_distance', 0))
        
        # Query OSM
        try:
            osm_data = query_osm_speed_limits(lat, lon)
            
            current = osm_data.get('current', 0)
            next_limit = osm_data.get('next', 0)
            next_distance = osm_data.get('next_distance', 0)
            
            # Cache
            self.cache.store(lat, lon, {
                'speed_limit': current,
                'next_speed_limit': next_limit,
                'next_speed_limit_distance': next_distance
            })
            
            return current, next_limit, next_distance
        except Exception as e:
            print(f"Speed limit query failed: {e}")
            return 0, 0, 0
            
    def update(self):
        """Main update loop."""
        if not self.enabled:
            return
            
        # Update inputs
        self.sm.update()
        
        if not self.update_position():
            return  # No valid GPS
            
        self.update_route()
        
        # Query OSM data
        self.upcoming_curves = self.query_upcoming_curvature(lookahead=500)
        (self.current_speed_limit, 
         self.next_speed_limit, 
         self.next_speed_limit_distance) = self.query_speed_limits()
        
        # Publish mapData
        self.publish_map_data()
        
    def publish_map_data(self):
        """Publish mapData cereal message."""
        dat = messaging.new_message('mapData')
        dat.valid = True
        
        dat.mapData.hasMapData = len(self.upcoming_curves) > 0 or self.current_speed_limit > 0
        
        # Curvature data for MTSC
        dat.mapData.upcomingCurvature = [
            {'distance': d, 'curvature': c} 
            for d, c in self.upcoming_curves
        ]
        
        # Speed limit data
        dat.mapData.speedLimit = self.current_speed_limit
        dat.mapData.nextSpeedLimit = self.next_speed_limit
        dat.mapData.nextSpeedLimitDistance = self.next_speed_limit_distance
        
        # Road name (if available)
        if self.current_route:
            dat.mapData.roadName = self.current_route[0].get('road_name', '')
            
        self.pm.send('mapData', dat)
        
    def run(self):
        """Main daemon loop."""
        rk = Ratekeeper(1.0)  # 1 Hz update rate
        
        while True:
            self.update()
            rk.keep_time()


def main():
    mapd = MapD()
    mapd.run()


if __name__ == "__main__":
    main()
```

---

## 5. Integration with MTSC

**Data Flow:**
```
MAPD (system/mapd/mapd.py)
    ↓
mapData message (cereal)
    ↓
MTSC (selfdrive/controls/lib/mtsc.py)
    ↓
speed target calculation
    ↓
controlsd (integration with longitudinal plan)
```

**MTSC Usage of MAPD Data:**
```python
# In mtsc.py

def update(self, map_data, v_ego):
    """Use MAPD curvature data for speed control."""
    
    # Get upcoming curves from MAPD
    upcoming = map_data.upcomingCurvature
    
    # Find curves in MTSC range (250-500m)
    for curve in upcoming:
        if 250 <= curve.distance <= 500:
            # Calculate speed target
            v_target = sqrt(self.a_comfort / curve.curvature)
            # ... apply to longitudinal plan
```

---

## 6. Parameter Management

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `EOPMapdEnabled` | Bool | `0` | Master toggle |
| `EOPMapdCacheSize` | Int | `1000` | Max cached locations |
| `EOPMapdMaxAge` | Int | `30` | Cache max age (days) |
| `EOPMapdRtkPrecision` | Bool | `1` | Use high-precision geohash with RTK |
| `EOPMapdAccuracyThresholdRtk` | Float | `0.1` | RTK accuracy threshold (10cm) |
| `EOPMapdAccuracyThresholdStandard` | Float | `10.0` | Standard GPS threshold (10m) |

---

## 7. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| OSM Overpass integration | ✅ Complete | `osm_client.py` |
| Curvature calculation | ✅ Complete | `curvature_calc.py` |
| Offline caching | ✅ Complete | `geohash_cache.py` (SQLite) |
| MTSC integration | ✅ Complete | Curvature queries working |
| Core Implementation | ✅ Complete | `system/mapd/mapd.py` |
| Cache database | ✅ Complete | SQLite geohash-based |
| Documentation | ✅ Complete | This document |

---

## 8. Related Documents

- [NAVD.md](./NAVD.md) - Navigation Daemon (route provider)
- [MTSC.md](../../controllers/core/MTSC.md) - Map Turn Speed Control (consumer)
- [RTK_IMPACT_ON_MAPD_NAVD.md](../../features/RTK_IMPACT_ON_MAPD_NAVD.md) - **RTK GPS impact analysis**
- [FrogPilot speed_limit_filler.py](/FrogPilot/frogpilot/system/speed_limit_filler.py) - Reference
