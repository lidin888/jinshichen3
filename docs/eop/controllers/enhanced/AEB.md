# Design Document: AEB (Automatic Emergency Braking)

> **Full Name:** Automatic Emergency Braking  
> **Component Type:** Safety Controller (inside `controlsd`)  
> **Complexity:** Very High  
> **Tier:** Enhanced Vision (requires stereo pipeline)  
> **Reference Implementation:** None - EOP original design  
> **EOP Integration:** `selfdrive/controls/lib/aeb.py`  
> **Status:** ⏳ Design Phase - **NOT FOR IMMEDIATE IMPLEMENTATION**

---

## 1. Objective

AEB provides last-resort emergency braking when a forward collision is imminent and the driver has not reacted. It is a **safety-critical** feature that operates independently of normal longitudinal control (ELON) and requires extensive validation before deployment.

**⚠️ CRITICAL DISTINCTION:**
- **ELON** = Comfort feature (smooth speed adjustment for surface quality)
- **AEB** = Emergency safety feature (hard braking to avoid collision)

---

## 2. Why AEB is Different from ELON

| Aspect | ELON | AEB |
|--------|------|-----|
| **Purpose** | Comfort | Safety (emergency only) |
| **Trigger** | Always active | Only when crash imminent |
| **Deceleration** | Gradual (-0.5 to -1.0 m/s²) | Hard (-3.0 to -6.0 m/s²) |
| **User Override** | Gas pedal overrides | Brake pedal cancels |
| **Regulatory** | Not required | May require compliance |
| **Testing** | Standard | Extensive safety validation |

---

## 3. Hardware Limitations & Scope

### 3.1 Stereo Range Limitation

| Speed | Stopping Distance | Stereo Range (50m) | Effective? |
|-------|-------------------|-------------------|------------|
| 30 km/h | 12m | ✅ Yes | Emergency only |
| 60 km/h | 36m | ⚠️ Marginal | Very late warning |
| 100 km/h | 85m | ❌ No | Insufficient range |

**Conclusion:** EOP AEB is **urban/low-speed only** due to stereo camera range limits.

### 3.2 Operating Envelope

```
AEB Active Range:
├── Speed: 0 - 60 km/h (urban/stop-and-go)
├── Distance: 10 - 50m (stereo reliable zone)
├── Object: Vehicles, pedestrians, cyclists
└── Conditions: Day/night, dry/wet (not heavy rain/snow)
```

---

## 4. Technical Architecture

### 4.1 System Context

```
┌─────────────────────────────────────────────────────────────────┐
│                    AEB SYSTEM CONTEXT                           │
└─────────────────────────────────────────────────────────────────┘

ELON (Normal Operation)
    ├── Surface quality adjustment
    ├── 3D lead following
    └── Comfort speed control
            ↓
    ┌─────────────────────────────────────┐
    │      AEB Safety Layer               │
    │  (selfdrive/controls/lib/           │
    │   aeb.py)            │
    │                                     │
    │  ┌──────────────┐  ┌──────────────┐ │
    │  │   Collision  │  │   Emergency  │ │
    │  │   Detection  │→ │    Braking   │ │
    │  │   (TTC < 1s) │  │              │ │
    │  └──────────────┘  └──────────────┘ │
    │           ↓              ↓          │
    │  ┌────────────────────────────────┐ │
    │  │      Override Normal Control   │ │
    │  │      (Hard braking -3 m/s²)    │ │
    │  └────────────────────────────────┘ │
    └─────────────────────────────────────┘
            ↓
    carControl.actuators.accel (emergency)
            ↓
    CarController (immediate brake)
```

### 4.2 AEB is NOT ELON

```
┌─────────────────────────────────────────────────────────────────┐
│              CONTROL HIERARCHY (Priority Order)                 │
└─────────────────────────────────────────────────────────────────┘

Priority 1 (Highest): Driver Input
    └── Brake pedal, gas pedal, steering

Priority 2: AEB (Emergency)
    └── Hard braking only when crash imminent
    └── CAN be overridden by driver brake

Priority 3: Normal Longitudinal Control
    ├── DLON (mode switching)
    ├── VTSC/MTSC (curve speeds)
    ├── MSLC (speed limits)
    └── ELON (surface comfort)

Priority 4 (Lowest): Base openpilot
    └── Longitudinal MPC
```

---

## 5. Core Algorithms

### 5.1 Collision Detection

```python
def detect_collision_imminent(grid_objects, v_ego, a_ego):
    """
    Detect if collision is imminent within 1 second.
    
    Returns:
        is_imminent: True if emergency braking required
        ttc: Time to collision (seconds)
        severity: Collision severity estimate
    """
    for obj in grid_objects:
        if obj.type not in [LEAD_CAR, LEAD_TRUCK, PEDESTRIAN, CYCLIST]:
            continue
        
        # Relative motion
        rel_v = obj.vx  # Negative if approaching
        rel_a = obj.ax
        distance = obj.x
        
        # Calculate Time-To-Collision
        if rel_v >= 0:
            continue  # Object moving away or same speed
        
        # Quadratic solution for TTC
        # distance + rel_v * t + 0.5 * rel_a * t² = 0
        discriminant = rel_v**2 - 2 * rel_a * distance
        
        if discriminant < 0:
            continue  # No collision
        
        ttc = (-rel_v - np.sqrt(discriminant)) / rel_a
        
        # AEB Trigger Conditions
        if ttc < 1.0 and distance < 50:  # Less than 1 second
            severity = calculate_severity(v_ego, rel_v, distance)
            return True, ttc, severity
    
    return False, float('inf'), 0
```

### 5.2 Emergency Braking Calculation

```python
def calculate_aeb_braking(v_ego, ttc, severity):
    """
    Calculate emergency braking deceleration.
    
    Returns:
        aeb_accel: Target acceleration (negative = braking)
    """
    # Maximum comfortable braking: -3.0 m/s²
    # Maximum emergency braking: -6.0 m/s²
    
    if ttc < 0.5:
        # Imminent crash - maximum braking
        return -6.0
    elif ttc < 1.0:
        # Moderate emergency
        severity_factor = min(severity, 1.0)
        return -3.0 - (3.0 * severity_factor)
    else:
        # Not yet emergency - let normal control handle
        return None
```

### 5.3 State Machine

```
┌─────────────────────────────────────────────────────────────────┐
│                    AEB STATE MACHINE                            │
└─────────────────────────────────────────────────────────────────┘

    ┌──────────────┐
    │   DISABLED   │ ← AEB disabled by user or no stereo
    └──────┬───────┘
           │ Enabled + stereo available
           ▼
    ┌──────────────┐     TTC > 2.0s
    │   STANDBY    │──────────────────┐
    │   (monitor)  │                  │
    └──────┬───────┘                  │
           │ TTC < 2.0s                │
           ▼                           │
    ┌──────────────┐     TTC > 2.0s    │
    │   WARNING    │───────────────────┤
    │  (pre-charge)│                  │
    └──────┬───────┘                  │
           │ TTC < 1.0s                │
           ▼                           │
    ┌──────────────┐     Brake pedal   │
    │   BRAKING    │───────────────────┤
    │  (emergency) │   OR TTC > 2.0s   │
    └──────┬───────┘                   │
           │ Object cleared            │
           ▼                           │
    ┌──────────────┐                   │
    │   RECOVERY   │───────────────────┘
    │ (return to   │
    │  normal)     │
    └──────────────┘
```

---

## 6. Safety Requirements

### 6.1 Mandatory Safety Features

| Feature | Implementation |
|---------|----------------|
| **Driver Override** | Brake pedal immediately cancels AEB |
| **Visual Warning** | Flashing red alert 2 seconds before braking |
| **Audible Warning** | Beep + voice "Brake!" 1 second before |
| **Gradual Engagement** | Pre-charge brakes before full application |
| **False Positive Mitigation** | 3-frame confirmation before activation |
| **Post-Event Logging** | Complete data capture for analysis |

### 6.2 Testing Requirements

Before AEB can be enabled:

```
Phase 1: Simulation (1000+ scenarios)
    ├── Various speeds (10-60 km/h)
    ├── Various objects (car, truck, pedestrian, cyclist)
    ├── Various conditions (dry, wet, night)
    └── False positive testing

Phase 2: Closed Course (500+ tests)
    ├── Foam obstacle targets
    ├── Balloon car targets
    ├── Real vehicle (low speed)
    └── Pedestrian dummy

Phase 3: Public Road (10000+ km)
    ├── Shadow mode (log only, no braking)
    ├── Validate false positive rate < 0.01%
    └── Validate detection rate > 95%

Phase 4: Regulatory (if required)
    ├── E-NCAP testing
    ├── IIHS testing
    └── NHTSA testing
```

---

## 7. EOP Implementation Plan

### 7.1 Files and Classes

| File | Purpose |
|------|---------|
| `selfdrive/controls/lib/aeb.py` | AEB controller class |
| `selfdrive/controls/controlsd.py` | Integration with safety override |

### 7.2 Class Structure

```python
# selfdrive/controls/lib/aeb.py

class AEB:
    """
    Automatic Emergency Braking Controller
    
    ⚠️ SAFETY-CRITICAL: This controller can apply hard braking.
    Extensive testing required before enabling.
    """
    
    # States
    STATE_DISABLED = 0
    STATE_STANDBY = 1
    STATE_WARNING = 2
    STATE_BRAKING = 3
    STATE_RECOVERY = 4
    
    # Thresholds
    TTC_WARNING = 2.0   # seconds
    TTC_BRAKING = 1.0   # seconds
    MAX_SPEED = 60 / 3.6  # 60 km/h in m/s
    
    def __init__(self):
        self.enabled = False  # Default OFF until validated
        self.state = self.STATE_DISABLED
        self.warning_time = 0.0
        
    def update(self, grid_objects, v_ego, a_ego, 
               brake_pressed, t):
        """
        Update AEB state and calculate emergency braking.
        
        Returns:
            aeb_accel: Emergency acceleration or None
            state: Current AEB state
            alert: Alert level (0-3)
        """
        # Always allow driver override
        if brake_pressed:
            return None, self.STATE_STANDBY, 0
        
        # Speed check
        if v_ego > self.MAX_SPEED:
            return None, self.STATE_STANDBY, 0
        
        # Detect collision
        is_imminent, ttc, severity = detect_collision_imminent(
            grid_objects, v_ego, a_ego
        )
        
        # State machine
        if self.state == self.STATE_STANDBY:
            if ttc < self.TTC_WARNING:
                self.state = self.STATE_WARNING
                self.warning_time = t
                
        elif self.state == self.STATE_WARNING:
            if ttc < self.TTC_BRAKING:
                self.state = self.STATE_BRAKING
            elif ttc > self.TTC_WARNING:
                self.state = self.STATE_STANDBY
                
        elif self.state == self.STATE_BRAKING:
            if not is_imminent:
                self.state = self.STATE_RECOVERY
                
        elif self.state == self.STATE_RECOVERY:
            if ttc > self.TTC_WARNING:
                self.state = self.STATE_STANDBY
        
        # Calculate braking
        if self.state == self.STATE_BRAKING:
            aeb_accel = calculate_aeb_braking(v_ego, ttc, severity)
            alert = 3  # Critical
        elif self.state == self.STATE_WARNING:
            aeb_accel = None
            alert = 2  # Warning
        else:
            aeb_accel = None
            alert = 0
            
        return aeb_accel, self.state, alert
```

---

## 8. Distinction from ELON

### 8.1 When Each Activates

| Scenario | ELON Response | AEB Response |
|----------|---------------|--------------|
| Rough road ahead | Gradual slow down (-0.5 m/s²) | No action |
| Car stopped 40m ahead | Smooth stop planning | No action (normal control handles) |
| Car suddenly cuts in | Slight adjustment | **Emergency braking if <1s** |
| Pedestrian steps out | No action (ELON doesn't handle) | **Emergency braking** |

### 8.2 Control Override Priority

```python
# In controlsd.py update loop:

# 1. Calculate normal longitudinal control
accel = longitudinal_mpc.update(...)

# 2. Apply ELON comfort adjustments (if enabled)
if elon_enabled:
    accel = elon.adjust_accel(accel, ...)

# 3. Check for AEB emergency (OVERRIDES everything)
aeb_accel, aeb_state, alert = aeb.update(...)
if aeb_accel is not None:
    accel = aeb_accel  # Hard emergency braking
    # Visual/audible warnings
```

---

## 9. Regulatory Considerations

### 9.1 Compliance Requirements

AEB may require compliance with:
- **E-NCAP** (Europe) - Auto emergency braking standards
- **IIHS** (USA) - Insurance Institute standards
- **NHTSA** (USA) - Federal requirements
- **UN R152** - AEB for M1/N1 vehicles

### 9.2 Documentation Required

- False positive rate testing
- Detection rate testing
- System failure modes analysis
- Driver override validation

---

## 10. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Design Document | ✅ Complete | This document |
| Safety Analysis | ⏳ Pending | Requires FMEA |
| Simulation Testing | ⏳ Pending | 1000+ scenarios |
| Closed Course Testing | ⏳ Pending | 500+ tests |
| Public Road Testing | ⏳ Pending | 10000+ km shadow |
| Regulatory Review | ⏳ Pending | If required |
| **NOT FOR PRODUCTION** | ⚠️ | Until fully validated |

---

## 11. Related Documents

- [EOP OVERVIEW](../../OVERVIEW.md) - EOP Architecture Overview
- [ELON.md](./ELON.md) - Enhanced Longitudinal Controller (comfort, NOT safety)
- [GRIDD.md](../../daemons/enhanced/GRIDD.md) - Object detection source

---

## 12. Summary: AEB vs ELON

| Question | Answer |
|----------|--------|
| Is AEB the same as ELON? | **NO** - Completely different purposes |
| Do we need both? | **YES** - ELON for comfort, AEB for emergency |
| Can AEB be implemented now? | **NO** - Requires extensive safety validation |
| When should AEB activate? | Only when crash is <1 second away |
| Who has priority? | AEB overrides ELON, but driver overrides both |
