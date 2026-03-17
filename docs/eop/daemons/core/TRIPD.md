# Design Document: TRIPD (Trip Statistics Daemon)

> **Note:** TripD is a **daemon** (background process). It runs as a separate process with its own event loop, managing real-time trip statistics tracking. See [NAMING_CONVENTIONS.md](../../NAMING_CONVENTIONS.md) for details.

---

## 1. Objective

TripD provides comprehensive trip statistics tracking for EnhancedOpenPilot (EOP), following the proven patterns from sunnypilot and frogpilot. It tracks lifetime, weekly, and trip-level metrics including distance, duration, engagement ratio, and drive counts.

### Key Features
- **Real-time tracking**: Distance, time, and engagement during drives
- **Multi-level statistics**: All-time, past week (rolling 7-day), Trip A, Trip B
- **Engagement ratio**: Percentage of time EOP is actively controlling the vehicle
- **Drive detection**: Automatic detection of drive start/end based on vehicle state
- **Persistence**: All statistics survive device reboots

---

## 2. Technical Architecture

### 2.1 Data Flow

```
carState (from card)
  ├── vEgo (speed) ───────┐
  ├── gasPressed ─────────┤
  ├── brakePressed ───────┤
  ├── steeringPressed ────┤
  └── gearShifter ────────┤
                          ▼
controlsState (from controlsd)
  ├── enabled ────────────┤
  └── active ─────────────┤
                          ▼
                       TripD
                          │
    ┌─────────────────────┼─────────────────────┐
    ▼                     ▼                     ▼
EOPTripTotalDistance  EOPTripUptimeOnroad  EOPTripTotalDrives
EOPTripLifetimeEngagementRatio
                          │
                          ▼
                   Daily Stats (rolling 7-day)
                   Trip A / Trip B (user resettable)
```

### 2.2 Core Metrics

| Metric | Source | Unit | Update Rate |
|--------|--------|------|-------------|
| **Distance** | `vEgo` integration | meters | 1 Hz |
| **Onroad Time** | `IsOnroad` state | seconds | Event-based |
| **Engaged Time** | `controlsState.enabled` | seconds | 1 Hz |
| **Drive Count** | Drive detection | count | Event-based |
| **Engagement Ratio** | `engaged_time / onroad_time` | percentage | Calculated on read |

### 2.3 Drive Detection Logic

A "drive" is defined as a continuous onroad session with significant movement:

```
Drive START conditions (ALL must be true):
1. IsOnroad transitions from false → true
2. vEgo > 0.5 m/s (1.8 km/h) for 5+ seconds
3. Gear not in PARK/NEUTRAL (for automatics)

Drive END conditions (ANY triggers end):
1. IsOnroad transitions from true → false
2. Vehicle stationary (vEgo < 0.3 m/s) for 60+ seconds
3. Gear in PARK for 10+ seconds
```

---

## 3. File, Class & Parameter Management

### 3.1 File Structure

```
selfdrive/tripd/
├── tripd.py          # Main daemon implementation
├── trip.py           # Trip data structures and calculations
└── tests/
    └── test_tripd.py # Unit tests
```

### 3.2 Class Structure

```python
class TripD:
    """
    Trip statistics daemon.
    
    Responsibilities:
    - Track distance via vEgo integration
    - Track onroad and engaged time
    - Detect drive starts/ends
    - Update persistent parameters
    - Manage daily rolling window
    """
    
class TripData:
    """Container for trip statistics (A/B/current)."""
    
class DailyStats:
    """Container for daily statistics."""
    
class DriveDetector:
    """State machine for drive start/end detection."""
```

### 3.3 Parameters (common/params_keys.h)

**Lifetime Statistics:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `EOPTripTotalDistance` | FLOAT | 0.0 | Total lifetime distance (meters) |
| `EOPTripTotalDrives` | INT | 0 | Total number of drives |
| `EOPTripUptimeOnroad` | FLOAT | 0.0 | Total onroad time (seconds) |
| `EOPTripUptimeEngaged` | FLOAT | 0.0 | Total engaged time (seconds) |
| `EOPTripLifetimeEngagementRatio` | FLOAT | 0.0 | Lifetime engagement % |

**Trip A/B Tracking:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `TripA_StartDistance` | FLOAT | 0.0 | Distance baseline for Trip A |
| `TripA_StartTime` | FLOAT | 0.0 | Time baseline for Trip A |
| `TripB_StartDistance` | FLOAT | 0.0 | Distance baseline for Trip B |
| `TripB_StartTime` | FLOAT | 0.0 | Time baseline for Trip B |
| `TripMode` | INT | 0 | Currently displayed trip (0=A, 1=B) |

**Daily Rolling Window:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `Daily_YYYY-MM-DD_Distance` | FLOAT | Distance for specific date |
| `Daily_YYYY-MM-DD_Time` | FLOAT | Onroad time for specific date |
| `Daily_YYYY-MM-DD_EngagedTime` | FLOAT | Engaged time for specific date |
| `Daily_YYYY-MM-DD_Drives` | INT | Drive count for specific date |

**Session State (CLEAR_ON_MANAGER_START):**
| Parameter | Type | Description |
|-----------|------|-------------|
| `TripSession_StartDistance` | FLOAT | Distance at session start |
| `TripSession_StartTime` | FLOAT | Time at session start |
| `TripSession_IsActive` | BOOL | Whether a drive is currently active |
| `TripSession_LastSaveTime` | FLOAT | Last parameter persist timestamp |

---

## 4. Implementation Details

### 4.1 Distance Calculation

Distance is calculated by integrating velocity over time:

```python
def update_distance(self, v_ego: float, dt: float) -> float:
    """
    Update total distance using trapezoidal integration.
    
    Args:
        v_ego: Current speed in m/s
        dt: Time delta since last update in seconds
    
    Returns:
        Distance increment in meters
    """
    # Use average of current and previous velocity
    v_avg = (v_ego + self.prev_v_ego) / 2.0
    distance_increment = v_avg * dt
    
    # Filter out noise when stationary
    if abs(v_avg) < 0.1:  # < 0.36 km/h
        distance_increment = 0.0
    
    self.total_distance += distance_increment
    self.prev_v_ego = v_ego
    
    return distance_increment
```

### 4.2 Engagement Tracking

Engagement ratio tracks when EOP is actively controlling the vehicle:

```python
def update_engagement(self, controls_state: capnp._DynamicStructReader, dt: float):
    """Update engaged time counters."""
    self.total_onroad_time += dt
    
    # Consider "engaged" when EOP is enabled and active
    if controls_state.enabled and controls_state.active:
        self.total_engaged_time += dt
        self.current_drive_engaged_time += dt
```

### 4.3 Daily Stats Management

The daemon maintains a 7-day rolling window:

```python
def update_daily_stats(self, distance: float, onroad_time: float, 
                       engaged_time: float, is_new_drive: bool):
    """Update today's statistics and clean up old entries."""
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Read current values
    day_distance = self.params.get_float(f"Daily_{today}_Distance")
    day_time = self.params.get_float(f"Daily_{today}_Time")
    day_engaged = self.params.get_float(f"Daily_{today}_EngagedTime")
    day_drives = self.params.get_int(f"Daily_{today}_Drives")
    
    # Update
    self.params.put_float(f"Daily_{today}_Distance", day_distance + distance)
    self.params.put_float(f"Daily_{today}_Time", day_time + onroad_time)
    self.params.put_float(f"Daily_{today}_EngagedTime", day_engaged + engaged_time)
    if is_new_drive:
        self.params.put_int(f"Daily_{today}_Drives", day_drives + 1)
    
    # Cleanup old entries (> 7 days)
    self._cleanup_old_daily_stats()
```

### 4.4 Main Loop (1 Hz)

```python
def run(self):
    """Main daemon loop."""
    self.rk = Ratekeeper(1.0, print_delay_threshold=None)
    
    while self.running:
        # Process messages
        for msg in self.sm['carState', 'controlsState', 'deviceState']:
            self.process_msg(msg)
        
        # Periodic persistence (every 5 seconds)
        if self.rk.frame % 5 == 0:
            self.persist_stats()
        
        self.rk.keep_time()
```

---

## 5. Comparison with Reference Forks

### 5.1 sunnypilot Approach

**Strengths:**
- Clean separation of concerns (statistics vs UI)
- Well-structured daily stats with rolling window
- Efficient parameter persistence strategy
- Proven UI integration with Qt

**Implementation Pattern:**
```python
# sunnypilot's approach uses a dedicated statistics module
# that updates params at 1 Hz during drives
class TripStatistics:
    def update(self, sm):
        if not sm['deviceState'].started:
            return
        # Update stats...
        self.save_stats()
```

### 5.2 frogpilot Approach

**Strengths:**
- Comprehensive metrics (fuel consumption, efficiency)
- Customizable trip reset triggers
- Integration with other FrogPilot features

**Key Difference:**
FrogPilot embeds trip tracking within the main control loop, while EOP uses a dedicated daemon for better separation of concerns.

### 5.3 EOP Design Decisions

| Aspect | sunnypilot | frogpilot | EOP Decision |
|--------|------------|-----------|--------------|
| **Architecture** | Dedicated module | Embedded in controls | **Dedicated daemon** (TripD) |
| **Update Rate** | 1 Hz | Variable | **1 Hz** (sufficient for statistics) |
| **Persistence** | Every 5 sec | Every drive | **Every 5 sec during drive** |
| **Daily Stats** | ✅ Yes | ❌ No | **✅ Yes** (rolling 7-day) |
| **Trip A/B** | ✅ Yes | ✅ Yes | **✅ Yes** |
| **Engagement Ratio** | ✅ Yes | ✅ Yes | **✅ Yes** |

---

## 6. Integration Points

### 6.1 UI Integration (drive_stats.cc)

The existing `DriveStats` widget in `selfdrive/ui/qt/widgets/drive_stats.cc` already reads from TripD's parameters:

```cpp
// TripD writes these parameters
std::string distance_str = params_.get("EOPTripTotalDistance");
std::string time_str = params_.get("EOPTripUptimeOnroad");
std::string drives_str = params_.get("EOPTripTotalDrives");
std::string engagement_str = params_.get("EOPTripLifetimeEngagementRatio");
```

### 6.2 Manager Integration

Add to `system/manager/process_config.py`:

```python
# Trip statistics daemon (always running to track offroad->onroad transitions)
PythonProcess("tripd", "selfdrive.tripd.tripd", always_run),
```

### 6.3 Cereal Messages

TripD subscribes to:
- `carState` - for vEgo, gear, pedal states
- `controlsState` - for enabled/active status
- `deviceState` - for onroad/offroad state

Optional future enhancement: Publish a `tripStatus` message for real-time UI updates.

---

## 7. Safety & Reliability

### 7.1 Data Integrity

- **Atomic updates**: Distance and time are updated together in a single transaction
- **Checksum verification**: Optional CRC for critical parameters
- **Backup values**: Maintain last-known-good values for recovery

### 7.2 Edge Cases

| Scenario | Handling |
|----------|----------|
| Sudden reboot during drive | Resume from last persisted values (< 5 sec loss) |
| Clock changes | Use monotonic time for calculations |
| GPS spoofing/invalid | Fall back to vEgo integration only |
| Very short drives (< 100m) | Counted but not displayed in UI |
| Negative distance increment | Clamped to 0 (safety) |

---

## 8. Testing Strategy

### 8.1 Unit Tests

```python
def test_distance_integration():
    """Test trapezoidal integration accuracy."""
    tripd = TripD()
    
    # Simulate 10 m/s for 10 seconds
    for _ in range(10):
        tripd.update_distance(v_ego=10.0, dt=1.0)
    
    assert abs(tripd.total_distance - 100.0) < 0.1

def test_drive_detection():
    """Test drive start/end detection logic."""
    detector = DriveDetector()
    
    # Simulate drive start
    assert detector.update(v_ego=5.0, is_onroad=True) == DriveEvent.START
    
    # Simulate drive continuation
    assert detector.update(v_ego=10.0, is_onroad=True) == DriveEvent.CONTINUE
    
    # Simulate drive end
    assert detector.update(v_ego=0.0, is_onroad=False) == DriveEvent.END
```

### 8.2 Integration Tests

- **Scenario 1**: Complete drive with engagement tracking
- **Scenario 2**: Multiple short drives in succession
- **Scenario 3**: Reboot during active drive
- **Scenario 4**: Week boundary rollover

---

## 9. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Distance Integration | ✅ Complete | Velocity integration at 1 Hz |
| Time Tracking | ✅ Complete | Onroad/engaged separation |
| Drive Detection | ✅ Complete | State machine (5s start, 60s stop) |
| Daily Stats | ✅ Complete | 7-day rolling window |
| Trip A/B | ✅ Complete | Resettable trip meters |
| Parameter Persistence | ✅ Complete | 5-second interval |
| Engagement Ratio | ✅ Complete | Real-time calculation |
| Core Implementation | ✅ Complete | `selfdrive/tripd/tripd.py` |
| Unit Tests | ⏳ Pending | Test cases defined |
| UI Integration | ✅ Done | DriveStats widget complete |

---

## 10. Future Enhancements

### 10.1 Short Term (Phase 1)
1. Implement basic TripD daemon
2. Integration with existing DriveStats UI
3. Unit tests for core calculations

### 10.2 Medium Term (Phase 2)
1. Add `tripStatus` cereal message for real-time updates
2. Fuel efficiency tracking (if vehicle reports fuel consumption)
3. Trip export functionality (CSV/JSON)

### 10.3 Long Term (Phase 3)
1. Cloud sync for statistics
2. Monthly/yearly aggregation
3. Driving score calculation (efficiency, smoothness)

---

## References

- [sunnypilot Trip Implementation](https://github.com/sunnypilot/sunnypilot) - Reference for statistics tracking
- [frogpilot Trip Features](https://github.com/FrogAi/FrogPilot) - Reference for comprehensive metrics
- [NAMING_CONVENTIONS.md](../../NAMING_CONVENTIONS.md) - EOP naming standards
- [OVERVIEW.md](../../OVERVIEW.md) - EOP architecture overview
