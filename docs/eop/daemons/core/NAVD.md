# Design Document: Navigation Daemon (NAVD)

> **Daemon Type:** System Service (always-on)  
> **Feature Category:** Core Vision (works without stereo)  
> **Complexity:** Medium  
> **Reference:** Standard navigation SDKs (HERE, Mapbox)  
> **EOP Integration:** `system/navd/navd.py`

---

## 1. Objective

NAVD provides turn-by-turn navigation data to the EOP pipeline. It bridges external map applications (HERE, Mapbox) running on a mobile device to the vehicle's ADAS systems via Bluetooth Low Energy (BLE).

**Why NAVD is Core Vision:**
- ✅ Works with only Road camera (8mm) - no stereo required
- ✅ Provides route data for MTSC (Map Turn Speed Control)
- ✅ Enables navigation-aware features (DLON, conditional E2E)
- ✅ GPS + Map data = strategic planning beyond vision range

**Key Benefits:**
- Turn-by-turn navigation on openpilot UI
- Route-aware speed planning (highway exits, curves)
- Destination-based E2E mode switching
- No dedicated display needed (uses mobile device)

---

## 2. Technical Architecture

### 2.1 System Context

```
┌─────────────────────────────────────────────────────────────────┐
│                     NAVD SYSTEM CONTEXT                         │
└─────────────────────────────────────────────────────────────────┘

Mobile Device (User's Phone)
┌─────────────────────────────────────────────────────────────┐
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │   HERE SDK   │ or │  Mapbox SDK  │ or │   Other App  │  │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘  │
│         └───────────────────┴───────────────────┘           │
│                          │                                  │
│                    ┌─────┴─────┐                           │
│                    │ EOP Mobile│                           │
│                    │   App     │                           │
│                    └─────┬─────┘                           │
└──────────────────────────┼──────────────────────────────────┘
                           │ BLE GATT
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                      EOP System                             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │ BluetoothD   │───→│    NAVD      │───→│    MAPD      │  │
│  │  (BLE)       │    │ (navd.py)    │    │ (mapd.py)    │  │
│  └──────────────┘    └──────┬───────┘    └──────┬───────┘  │
│                             │                    │          │
│                             ▼                    ▼          │
│                       ┌──────────────┐    ┌──────────────┐  │
│                       │ navInstruction│   │   mapData    │  │
│                       │ navRoute      │   │              │  │
│                       └──────┬───────┘    └──────┬───────┘  │
│                              │                   │          │
│                              ▼                   ▼          │
│                       ┌──────────────────────────────────┐  │
│                       │         controlsd               │  │
│                       │  (uses data for planning)       │  │
│                       └──────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 BLE Data Link

**GATT Service:** EOP Navigation Service

**Characteristics:**
| Characteristic | Direction | Data | Frequency |
|----------------|-----------|------|-----------|
| `NAV_ROUTE` | Phone → EOP | Route polyline (lat/lon array) | On route change |
| `NAV_INSTRUCTION` | Phone → EOP | Current maneuver | Every 1s or on change |
| `NAV_HEARTBEAT` | Phone → EOP | Alive timestamp | Every 2s |
| `NAV_STATUS` | EOP → Phone | Connection status | On change |

**Protocol:** JSON payloads

```json
// NAV_ROUTE payload
{
  "version": 1,
  "route_id": "uuid-string",
  "waypoints": [
    {"lat": 37.7749, "lon": -122.4194, "type": "start"},
    {"lat": 37.7849, "lon": -122.4094, "type": "via"},
    {"lat": 37.7949, "lon": -122.3994, "type": "destination"}
  ],
  "polyline": "encoded_polyline_string",
  "total_distance": 15234,
  "total_duration": 1200
}
```

```json
// NAV_INSTRUCTION payload
{
  "version": 1,
  "route_id": "uuid-string",
  "instruction": {
    "type": "turn_left",
    "text": "Turn left onto Main Street",
    "distance": 250,
    "duration": 30
  },
  "current_road": "Oak Avenue",
  "next_road": "Main Street",
  "progress": {
    "distance_remaining": 15234,
    "duration_remaining": 1200
  }
}
```

### 2.3 NAVD Daemon

**File:** `system/navd/navd.py`
**Class:** `NavD`

```python
class NavD:
    """
    Navigation Daemon
    
    Receives navigation data via BLE and publishes cereal messages
    for consumption by other EOP components.
    """
    
    def __init__(self):
        self.pm = messaging.PubMaster(['navInstruction', 'navRoute'])
        self.sm = messaging.SubMaster(['gpsLocationExternal', 'carState'])
        
        self.current_route = None
        self.last_instruction = None
        self.heartbeat_time = 0
        
    def process_ble_message(self, message):
        """Process incoming BLE navigation message."""
        msg_type = message.get('type')
        
        if msg_type == 'route':
            self.current_route = self._parse_route(message)
            self._publish_route()
            
        elif msg_type == 'instruction':
            self.last_instruction = self._parse_instruction(message)
            self._publish_instruction()
            
        elif msg_type == 'heartbeat':
            self.heartbeat_time = time.monotonic()
            
    def validate_position(self):
        """
        Cross-check phone GPS with vehicle GPS.
        
        Returns:
            is_valid: True if positions match within threshold
        """
        if self.current_route is None:
            return False
            
        # Get vehicle GPS from pigeond
        vehicle_gps = self.sm['gpsLocationExternal']
        
        # Route start should match vehicle position
        route_start = self.current_route.waypoints[0]
        distance = haversine_distance(
            vehicle_gps.latitude, vehicle_gps.longitude,
            route_start['lat'], route_start['lon']
        )
        
        # Allow 50m deviation (parking lot, etc.)
        return distance < 50.0
        
    def run(self):
        """Main daemon loop."""
        rk = Ratekeeper(1.0)  # 1 Hz
        
        while True:
            self.sm.update()
            
            # Check heartbeat timeout
            if time.monotonic() - self.heartbeat_time > 5.0:
                self._handle_connection_lost()
                
            # Validate position match
            if not self.validate_position():
                self._flag_invalid_navigation()
                
            rk.keep_time()
```

### 2.4 Cereal Messages

**navInstruction:**
```python
navInstruction = {
  'type': 'turn_left',  # maneuver type
  'text': 'Turn left onto Main St',  # display text
  'distance': 250,  # meters to maneuver
  'displayDistance': '250 m',  # formatted
  'showFull': True,  # show full instruction
  'speedLimit': 50,  # km/h (if available)
}
```

**navRoute:**
```python
navRoute = {
  'waypoints': [...],  # array of lat/lon
  'currentWaypoint': 3,  # index of current waypoint
  'totalDistance': 15234,  # meters
  'totalDuration': 1200,  # seconds
}
```

---

## 3. Why NAVD is Core Vision (Not Enhanced Vision)

### Hardware Requirements Comparison

| Feature | Road Camera (8mm) | Wide Camera | Stereo | GPS | OSM |
|---------|-------------------|-------------|--------|-----|-----|
| **VTSC** | ✅ Required | ❌ No | ❌ No | ❌ No | ❌ No |
| **MTSC** | ❌ No | ❌ No | ❌ No | ✅ Required | ✅ Required |
| **NAVD** | ❌ No | ❌ No | ❌ No | ✅ Required | ❌ No |
| **MAPD** | ❌ No | ❌ No | ❌ No | ✅ Required | ✅ Required |
| **GRIDD** | ❌ No | ❌ No | ✅ Required | ❌ No | ❌ No |
| **STEREO** | ❌ No | ❌ No | ✅ Required | ❌ No | ❌ No |

**Key Insight:** NAVD requires only GPS (not vision), so it works on all hardware grades including base RK3588 without stereo cameras.

**RTK Enhancement:** With ZED-F9P RTK, NAVD provides lane-level navigation with 2m validation threshold (vs 50m for standard GPS). See [RTK impact analysis](../../features/RTK_IMPACT_ON_MAPD_NAVD.md).

### Tier Classification

| Tier | Features | Hardware |
|------|----------|----------|
| **Core Vision** | ALCC, DLAT, DLON, VTSC, MTSC, **NAVD**, **MAPD**, SOC, RED | Road + Wide + GPS |
| **Enhanced Vision** | STEREO, GRIDD, RECORDD | + Stereo cameras |

---

## 4. Integration with Other Features

### NAVD → MTSC Data Flow

```
NAVD (BLE from phone)
    ↓
navRoute message (cereal)
    ↓
MAPD (queries OSM along route)
    ↓
mapData message (curvature ahead)
    ↓
MTSC (calculates speed targets)
    ↓
controlsd (applies speed limits)
```

### NAVD → DLON Integration

```python
# In dlon.py

def check_navigation_trigger(self, nav_instruction):
    """
    Check if navigation indicates upcoming maneuver.
    
    Used by DLON to switch to E2E mode for intersections.
    """
    if nav_instruction is None:
        return False
        
    # Upcoming turn/exit within 500m
    if nav_instruction.distance < 500:
        if nav_instruction.type in ['turn_left', 'turn_right', 'exit_right', 'exit_left']:
            return True
            
    return False
```

---

## 5. Reference Implementation Analysis

### 5.1 Stock OpenPilot NAVD

**Status:** Stock openpilot has basic NAVD but limited features.

**Limitations:**
- ❌ No BLE integration (requires Comma Prime)
- ❌ Limited SDK support
- ❌ No MTSC integration

### 5.2 EOP Enhancements

| Feature | Stock OP | EOP NAVD |
|---------|----------|----------|
| BLE integration | ❌ No | ✅ Yes |
| HERE SDK | ❌ No | ✅ Yes |
| Mapbox SDK | ❌ No | ✅ Yes |
| MTSC feed | ❌ No | ✅ Yes |
| Position validation | ❌ No | ✅ Yes |

---

## 6. Parameter Management

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `EOPNavEnabled` | Bool | `0` | Master toggle |
| `EOPNavSource` | String | `"None"` | "HERE", "Mapbox", or "None" |
| `EOPNavRtkValidation` | Bool | `1` | Use tight validation with RTK |
| `EOPNavValidationThresholdRtk` | Float | `2.0` | RTK validation threshold (2m) |
| `EOPNavValidationThresholdStandard` | Float | `50.0` | Standard threshold (50m) |
| `EOPNavLaneGuidance` | Bool | `1` | Lane-level guidance with RTK |

---

## 7. Safety Constraints

| Constraint | Implementation |
|------------|----------------|
| **Encryption** | BLE pairing required |
| **Heartbeat** | 5s timeout → navigation disabled |
| **Position validation** | Max 50m deviation from route |
| **Fallback** | Graceful disable if connection lost |

---

## 8. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| BLE GATT Service | ✅ Done | `bluetoothd` implements NAV service |
| NAVD Core | ✅ Complete | `system/navd/navd.py` |
| Mobile App Spec | ✅ Complete | JSON protocol defined |
| HERE Integration | ⏳ Pending | SDK integration |
| Mapbox Integration | ⏳ Pending | SDK integration |
| User Toggle | ✅ Done | `EopPanel` with source selector |

---

## 9. Related Documents

- [MAPD.md](./MAPD.md) - Map Daemon (consumer of NAVD data)
- [BLUETOOTHD.md](./BLUETOOTHD.md) - BLE implementation
- [MTSC.md](../../controllers/core/MTSC.md) - Uses NAVD route data
- [RTK_IMPACT_ON_MAPD_NAVD.md](../../features/RTK_IMPACT_ON_MAPD_NAVD.md) - **RTK GPS impact on navigation**
- [CORE_FEATURES_INDEX.md](../features/CORE_FEATURES_INDEX.md) - Feature overview
