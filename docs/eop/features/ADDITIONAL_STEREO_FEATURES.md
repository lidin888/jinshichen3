# Additional Features from Stereo Pipeline & NPU Models

> **Analysis of:** GRIDD, PP-LiteSeg, SceneSeg, Dual YOLO, Stereo Depth  
> **Purpose:** Identify additional features possible with current hardware  
> **Last Updated:** 2026-03-15

---

## 1. Current Stereo/NPU Pipeline Capabilities

### 1.1 What We Already Have

| Component | Model | Output | NPU Core |
|-----------|-------|--------|----------|
| **SceneSeg** | Custom segmentation | 19 classes (road, vehicle, pedestrian, etc.) | Core 1 |
| **PP-LiteSeg** | Lightweight segmentation | Road mask, lane boundaries | Core 1 |
| **YOLO-Road** | YOLO-nano | 80 COCO classes from 8mm camera | Core 2 |
| **YOLO-Stereo** | YOLO-nano | 80 COCO classes from 2.8mm camera | Core 2 |
| **SGBM Depth** | OpenCV/Custom | 1280x720 depth map | CPU (A76) |
| **GRIDD Fusion** | BEV projection | 3D occupancy grid | CPU (A76) |

### 1.2 Untapped Capabilities

```
SceneSeg Output Classes (19 total):
├── 0: Road
├── 1: Sidewalk
├── 2: Building
├── 3: Wall
├── 4: Fence
├── 5: Pole
├── 6: Traffic Light  ← UNUSED
├── 7: Traffic Sign    ← UNUSED
├── 8: Vegetation
├── 9: Terrain
├── 10: Sky
├── 11: Person
├── 12: Rider
├── 13: Car
├── 14: Truck
├── 15: Bus
├── 16: Train
├── 17: Motorcycle
└── 18: Bicycle

PP-LiteSeg Output:
├── Drivable area mask
├── Lane line masks
└── Road boundary edges

YOLO Output (80 COCO classes):
├── vehicle (car, truck, bus, motorcycle)
├── person
├── traffic light      ← UNUSED
├── stop sign          ← UNUSED
├── fire hydrant
├── etc.
```

---

## 2. Potential Additional Features

### 2.1 Traffic Light Detection (TLD) ⭐ HIGH VALUE

**What we need:**
- SceneSeg already detects "Traffic Light" class (class 6)
- YOLO already detects traffic lights (COCO)
- Just need to add logic to interpret state (red/yellow/green)

**Implementation:**
```python
class TrafficLightDetector:
    """Detect and interpret traffic light state."""
    
    def detect(self, scene_seg, yolo_detections):
        # Get traffic light regions from SceneSeg
        tl_mask = scene_seg == 6  # Traffic light class
        
        # Get traffic light bounding boxes from YOLO
        tl_boxes = [d for d in yolo_detections if d.class == 'traffic light']
        
        # Extract traffic light ROI from camera frame
        for box in tl_boxes:
            roi = frame[box.y1:box.y2, box.x1:box.x2]
            state = classify_light_state(roi)  # red/yellow/green
            
        return traffic_lights_with_state
```

**Use Cases:**
- DLON can use for E2E mode switching (stop at red)
- Speed limit compliance (don't run red lights)
- Safety warning if running red detected

**Effort:** Low (models exist, just add logic)

---

### 2.2 Stop Sign Detection (SSD)

**What we need:**
- YOLO detects stop signs (COCO class)
- Just need to add recognition logic

**Use Cases:**
- DLON mode switching (stop at stop signs in E2E)
- MSLC integration (0 speed limit at stop signs)

**Effort:** Low

---

### 2.3 Road Condition Detection (RCD)

**What we need:**
- PP-LiteSeg road mask
- SceneSeg terrain/road classes
- Stereo depth for surface texture

**Implementation:**
```python
class RoadConditionAnalyzer:
    """Detect road surface conditions."""
    
    def analyze(self, pp_liteseg, scene_seg, stereo_depth):
        # Wet road detection
        # - Road mask reflectivity (from camera)
        # - Depth map noise (wet surfaces = noisier)
        
        # Snow/Ice detection
        # - SceneSeg terrain class changes
        # - Road color analysis (white/gray)
        
        # Pothole detection (basic)
        # - Depth anomalies on road surface
        
        return road_condition: {dry, wet, snow, ice}
```

**Use Cases:**
- ELON: Adjust speed for wet/icy roads
- VTSC: More conservative curve speeds in rain
- Safety warning for hazardous conditions

**Effort:** Medium (requires validation)

---

### 2.4 Construction Zone Detection (CZD)

**What we need:**
- SceneSeg fence/wall classes (detect barriers)
- YOLO detects construction vehicles/equipment
- GRIDD detects unusual road geometry

**Use Cases:**
- DLON: Switch to Laneless mode (lane lines may be wrong)
- ELAT: More conservative lateral offsets
- Speed reduction recommendation

**Effort:** Medium

---

### 2.5 Tunnel/Bridge Detection

**What we need:**
- SceneSeg sky class (sudden disappearance = tunnel)
- Stereo depth (infinity distance = bridge)
- GPS + MAPD validation

**Use Cases:**
- GPS quality degradation warning
- Lighting adjustment preparation
- Map matching validation

**Effort:** Low

---

### 2.6 Crosswalk/Pedestrian Priority Detection

**What we need:**
- SceneSeg sidewalk + person classes
- YOLO pedestrian detection
- Stereo depth for pedestrian position

**Use Cases:**
- ELON: Prepare to stop for crossing pedestrians
- Safety warning if pedestrian enters road
- MSLC: 0 speed limit in school zones (if map data available)

**Effort:** Low-Medium

---

### 2.7 Road Marking Recognition (RMR)

**What we need:**
- PP-LiteSeg lane line masks
- Additional classification on lane line types

**Detectable Markings:**
- Stop lines
- Yield lines
- Arrow directions (left/right/straight)
- Crosswalks
- Bus stops

**Use Cases:**
- Stop line detection for traffic light compliance
- Lane change validation (arrow directions)
- Bus stop detection for transit priority

**Effort:** Medium (requires training data)

---

### 2.8 Obstacle Classification Enhancement

**What we already have:**
- YOLO: 80 COCO classes
- GRIDD: 3D positions

**Enhancement:**
- Track object types over time
- Predict object behavior (pedestrian crossing vs standing)
- Animal detection (if YOLO includes animal classes)

**Use Cases:**
- ELAT: Different avoidance for pedestrian vs trash can
- ELON: Different following distance for truck vs car

**Effort:** Low

---

## 3. Recommended Priority Order

### Phase 1: Low Effort, High Value

| # | Feature | Effort | Value | Models Used |
|---|---------|--------|-------|-------------|
| 1 | **Traffic Light Detection** | Low | High | SceneSeg + YOLO |
| 2 | **Stop Sign Detection** | Low | High | YOLO |
| 3 | **Tunnel/Bridge Detection** | Low | Medium | SceneSeg |

### Phase 2: Medium Effort

| # | Feature | Effort | Value | Models Used |
|---|---------|--------|-------|-------------|
| 4 | **Road Condition Analysis** | Medium | High | PP-LiteSeg + Stereo |
| 5 | **Crosswalk Detection** | Low-Medium | Medium | SceneSeg + YOLO |
| 6 | **Construction Zone** | Medium | Medium | SceneSeg + GRIDD |

### Phase 3: Higher Effort

| # | Feature | Effort | Value | Models Used |
|---|---------|--------|-------|-------------|
| 7 | **Road Marking Recognition** | Medium | High | PP-LiteSeg + training |
| 8 | **Obstacle Behavior Prediction** | High | Medium | YOLO + tracking |

---

## 4. Implementation Examples

### 4.1 Traffic Light Detection Module

```python
# selfdrive/controls/lib/eop_tld_detector.py

class TrafficLightDetector:
    """
    Traffic Light State Detection
    
    Uses SceneSeg for localization and image processing for state.
    """
    
    STATES = ['UNKNOWN', 'RED', 'YELLOW', 'GREEN']
    
    def __init__(self):
        self.history = []  # State history for filtering
        
    def detect(self, frame, scene_seg, yolo_dets):
        """
        Detect traffic lights and their states.
        
        Returns:
            List of (distance, state, confidence) tuples
        """
        tls = []
        
        # Method 1: YOLO detections
        for det in yolo_dets:
            if det.class_name == 'traffic light':
                # Extract ROI
                x1, y1, x2, y2 = det.bbox
                roi = frame[y1:y2, x1:x2]
                
                # Simple color classification
                state = self._classify_by_color(roi)
                distance = det.distance  # From stereo if available
                
                tls.append({
                    'distance': distance,
                    'state': state,
                    'confidence': det.confidence,
                    'bbox': det.bbox
                })
        
        # Method 2: SceneSeg validation
        seg_tl_mask = (scene_seg == 6)  # Traffic light class
        # Validate YOLO detections with segmentation mask
        
        # Temporal filtering
        filtered = self._temporal_filter(tls)
        return filtered
    
    def _classify_by_color(self, roi):
        """Classify traffic light state by dominant color."""
        # Convert to HSV for better color separation
        hsv = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV)
        
        # Red mask (two ranges in HSV)
        lower_red1 = np.array([0, 100, 100])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([160, 100, 100])
        upper_red2 = np.array([180, 255, 255])
        
        red_mask = cv2.inRange(hsv, lower_red1, upper_red1) | \
                   cv2.inRange(hsv, lower_red2, upper_red2)
        
        # Yellow mask
        lower_yellow = np.array([20, 100, 100])
        upper_yellow = np.array([40, 255, 255])
        yellow_mask = cv2.inRange(hsv, lower_yellow, upper_yellow)
        
        # Green mask
        lower_green = np.array([40, 100, 100])
        upper_green = np.array([80, 255, 255])
        green_mask = cv2.inRange(hsv, lower_green, upper_green)
        
        # Count pixels
        red_pixels = np.sum(red_mask > 0)
        yellow_pixels = np.sum(yellow_mask > 0)
        green_pixels = np.sum(green_mask > 0)
        
        # Classify by majority
        counts = [red_pixels, yellow_pixels, green_pixels]
        states = ['RED', 'YELLOW', 'GREEN']
        
        if max(counts) < 10:  # Too few color pixels
            return 'UNKNOWN'
            
        return states[np.argmax(counts)]
    
    def _temporal_filter(self, detections):
        """Filter detections using temporal consistency."""
        self.history.append(detections)
        self.history = self.history[-5:]  # Keep last 5 frames
        
        # Require 3/5 frames agreement
        # Implementation omitted for brevity
        return detections
```

### 4.2 Road Condition Module

```python
# selfdrive/pathd/road_condition.py

class RoadConditionAnalyzer:
    """
    Analyze road surface conditions using available sensors.
    """
    
    CONDITIONS = ['DRY', 'WET', 'SNOW', 'ICE', 'UNKNOWN']
    
    def __init__(self):
        self.wet_confidence = 0.0
        
    def analyze(self, camera_frame, pp_liteseg_mask, stereo_depth, 
                vehicle_sensors):
        """
        Determine road surface condition.
        
        Uses multiple cues:
        1. Visual appearance (specularity, color)
        2. Stereo depth noise (wet = more noise)
        3. Vehicle sensors (wipers, wheel slip if available)
        """
        condition = 'DRY'
        confidence = 1.0
        
        # Cue 1: Visual specularity (wet roads are more reflective)
        road_roi = self._extract_road_roi(camera_frame, pp_liteseg_mask)
        specularity = self._calculate_specularity(road_roi)
        
        # Cue 2: Stereo depth noise
        depth_noise = self._calculate_depth_noise(stereo_depth, pp_liteseg_mask)
        
        # Cue 3: Color analysis (snow = very bright)
        brightness = np.mean(road_roi)
        
        # Combine cues
        if specularity > 0.6 and depth_noise > 0.3:
            condition = 'WET'
            confidence = min(specularity, depth_noise)
        elif brightness > 200:  # Very bright road
            condition = 'SNOW'
            confidence = (brightness - 200) / 55
        
        # Temporal smoothing
        self.wet_confidence = 0.9 * self.wet_confidence + 0.1 * confidence
        
        return {
            'condition': condition,
            'confidence': self.wet_confidence,
            'recommendation': self._get_recommendation(condition)
        }
    
    def _get_recommendation(self, condition):
        """Get speed/adjustment recommendation."""
        recommendations = {
            'DRY': {'speed_factor': 1.0, 'lat_accel_factor': 1.0},
            'WET': {'speed_factor': 0.8, 'lat_accel_factor': 0.7},
            'SNOW': {'speed_factor': 0.6, 'lat_accel_factor': 0.5},
            'ICE': {'speed_factor': 0.5, 'lat_accel_factor': 0.3},
        }
        return recommendations.get(condition, recommendations['DRY'])
```

---

## 5. NPU Core Utilization

### Current Allocation

| Core | Current Usage | Additional Features |
|------|---------------|---------------------|
| 0 | driving_vision (2.0 TOPS) | No room |
| 1 | SceneSeg + PP-LiteSeg (1.5 TOPS) | +TLD classifier (0.2 TOPS) |
| 2 | Dual YOLO + Policy (1.3 TOPS) | +Behavior prediction (0.3 TOPS) |

### With Additional Features

| Core | With Add-ons | Total TOPS |
|------|--------------|------------|
| 0 | driving_vision | 2.0 / 2.0 |
| 1 | SceneSeg + PP-LiteSeg + TLD | 1.7 / 2.0 |
| 2 | Dual YOLO + Policy + Behavior | 1.6 / 2.0 |

**Conclusion:** Can add TLD and basic behavior prediction within NPU budget.

---

## 6. Recommended Next Steps

### Immediate (Week 1-2)
1. **Traffic Light Detection**
   - Implement color classification
   - Integrate with DLON for E2E stopping
   - Shadow mode testing

### Short Term (Week 3-4)
2. **Stop Sign Detection**
   - Use existing YOLO detection
   - Add to DLON triggers

3. **Road Condition Analysis**
   - Implement specularity detection
   - Integrate with ELON for speed adjustment

### Medium Term (Month 2)
4. **Road Marking Recognition**
   - Collect training data
   - Train classifier
   - Integrate with MSLC

---

## 7. Summary

| Feature | Status | Recommenation |
|---------|--------|---------------|
| **Traffic Light Detection** | 🔴 Not implemented | **Implement first** |
| **Stop Sign Detection** | 🔴 Not implemented | **Implement second** |
| **Road Condition** | 🔴 Not implemented | Implement third |
| Road Marking Recognition | 🔴 Not implemented | Low priority |
| Construction Zone | 🔴 Not implemented | Nice to have |
| Crosswalk Detection | 🟡 Partial (person detect) | Enhance existing |

**Key Point:** We have the models (SceneSeg, YOLO) - we just need to add the logic!
