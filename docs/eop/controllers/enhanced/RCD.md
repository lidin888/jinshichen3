# Design Document: RCD (Road Condition Detection)

> **Full Name:** Road Condition Detection  
> **Component Type:** Module inside `pathd`  
> **Complexity:** Medium  
> **Tier:** Enhanced Vision (uses stereo + camera + segmentation)  
> **EOP Integration:** `selfdrive/pathd/rcd.py` (PathD module) (module within PathD)  

---

## 1. Objective

RCD detects road surface conditions (dry, wet, snow, ice) using existing camera, stereo depth, and segmentation models. It enables automatic speed adjustment for hazardous conditions without requiring additional hardware like rain sensors.

**Key Benefits:**
- **Automatic Wet Road Detection:** Reduce speed when roads are wet
- **Snow/Ice Warning:** Alert driver and reduce speeds in winter conditions
- **No Extra Hardware:** Uses existing cameras and NPU models
- **ELON Integration:** Feed surface quality data for speed adjustments

---

## 2. How RCD Detects Road Conditions

### 2.1 Detection Methods

RCD uses **three independent cues** that are fused together:

```
┌─────────────────────────────────────────────────────────────────┐
│                    RCD DETECTION PIPELINE                       │
└─────────────────────────────────────────────────────────────────┘

CUE 1: Visual Appearance (Camera Frame)
    └── Wet roads are more reflective (specular highlights)
    └── Snow is very bright (high luminance)
    └── Dry roads are matte (diffuse reflection)
            ↓
    ┌──────────────────┐
    │ Specularity Score│ 0.0 (dry) to 1.0 (very wet)
    └──────────────────┘

CUE 2: Stereo Depth Noise Analysis
    └── Wet surfaces create depth estimation errors
    └── Water reflections confuse stereo matching
    └── Dry roads have consistent depth
            ↓
    ┌──────────────────┐
    │ Depth Noise Score│ 0.0 (dry) to 1.0 (very noisy)
    └──────────────────┘

CUE 3: Segmentation + Color
    └── SceneSeg road class color analysis
    └── PP-LiteSeg road mask brightness
    └── White/gray roads = snow likely
            ↓
    ┌──────────────────┐
    │ Brightness Score │ 0.0 (dark) to 1.0 (very bright)
    └──────────────────┘
            ↓
    ┌─────────────────────────────────────┐
    │         FUSION LOGIC                │
    │  Combine all three cues with        │
    │  temporal smoothing                 │
    └─────────────────────────────────────┘
            ↓
    Road Condition: {DRY, WET, SNOW, ICE}
```

---

## 3. Detailed Detection Methods

### 3.1 Cue 1: Visual Specularity (Wet Road Detection)

**Physics:** Wet roads create specular (mirror-like) reflections of headlights, streetlights, and sky.

```python
def detect_wet_by_specularity(camera_frame, road_mask):
    """
    Detect wet roads by measuring specular reflections.
    
    Wet road = bright spots (glare) on road surface
    """
    # Extract road region only
    road_roi = camera_frame * road_mask[:, :, np.newaxis]
    
    # Convert to grayscale
    gray = cv2.cvtColor(road_roi, cv2.COLOR_RGB2GRAY)
    
    # Method A: Detect bright spots (specular highlights)
    # Wet roads have bright reflections
    _, bright_mask = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)
    
    # Count bright pixels as ratio of road area
    bright_ratio = np.sum(bright_mask > 0) / np.sum(road_mask > 0)
    
    # Method B: Local contrast analysis
    # Wet roads have high local variance (bright spots on dark background)
    local_std = cv2.blur(cv2.convertScaleAbs(cv2.Laplacian(gray, cv2.CV_64F)), (15, 15))
    specularity_score = np.mean(local_std) / 255.0
    
    # Combine methods
    wet_score = 0.6 * bright_ratio + 0.4 * specularity_score
    
    return min(wet_score, 1.0)
```

**Expected Values:**
- Dry road: 0.0 - 0.3 (low specularity)
- Wet road: 0.4 - 0.8 (moderate specularity)
- Very wet/puddles: 0.8 - 1.0 (high specularity)

---

### 3.2 Cue 2: Stereo Depth Noise

**Physics:** Wet surfaces create reflections that confuse stereo matching algorithms, resulting in noisy depth maps.

```python
def detect_wet_by_depth_noise(stereo_depth, road_mask):
    """
    Detect wet roads by analyzing stereo depth noise.
    
    Wet surfaces = more depth estimation errors
    """
    # Extract road depth values
    road_depth = stereo_depth[road_mask > 0]
    
    if len(road_depth) < 100:
        return 0.0
    
    # Method A: Local variance in depth
    # Wet roads have higher local variance
    depth_variance = np.var(road_depth)
    
    # Normalize (calibrated for typical road variance)
    # Dry road variance ~ 0.01-0.05
    # Wet road variance ~ 0.1-0.3
    variance_score = min(depth_variance / 0.3, 1.0)
    
    # Method B: Invalid depth pixel ratio
    # Wet surfaces often produce invalid depth (0 or inf)
    invalid_ratio = np.sum(road_depth <= 0) / len(road_depth)
    
    # Combine
    noise_score = 0.7 * variance_score + 0.3 * invalid_ratio
    
    return noise_score
```

**Expected Values:**
- Dry road: 0.0 - 0.3 (clean depth)
- Wet road: 0.4 - 0.7 (noisy depth)
- Very wet: 0.7 - 1.0 (very noisy depth)

---

### 3.3 Cue 3: Brightness + Segmentation (Snow Detection)

**Physics:** Snow-covered roads are significantly brighter than normal asphalt.

```python
def detect_snow_by_brightness(camera_frame, road_mask, scene_seg):
    """
    Detect snow-covered roads by brightness analysis.
    
    Snow = very bright road surface
    """
    # Extract road region
    road_roi = camera_frame * road_mask[:, :, np.newaxis]
    
    # Convert to LAB color space (L = luminance)
    lab = cv2.cvtColor(road_roi, cv2.COLOR_RGB2LAB)
    luminance = lab[:, :, 0]
    
    # Average road brightness (0-255)
    avg_brightness = np.mean(luminance[road_mask > 0])
    
    # Check SceneSeg terrain class
    # SceneSeg class 9 = terrain (often snow in winter)
    terrain_mask = (scene_seg == 9)
    terrain_ratio = np.sum(terrain_mask) / np.sum(road_mask)
    
    # Brightness score
    # Dry asphalt: 30-80
    # Wet asphalt: 20-60
    # Snow: 180-250
    if avg_brightness < 100:
        snow_score = 0.0
    elif avg_brightness > 200:
        snow_score = 1.0
    else:
        snow_score = (avg_brightness - 100) / 100
    
    # Boost score if terrain class detected
    snow_score = min(snow_score + 0.2 * terrain_ratio, 1.0)
    
    return snow_score
```

**Expected Values:**
- Dry/wet road: 0.0 - 0.2 (dark)
- Light snow: 0.3 - 0.6 (grayish)
- Heavy snow: 0.7 - 1.0 (bright white)

---

## 4. Fusion Logic

### 4.1 Combining All Cues

```python
class RCD:
    def __init__(self):
        self.wet_ema = 0.0
        self.snow_ema = 0.0
        self.alpha = 0.1  # EMA smoothing factor
        
    def analyze(self, camera_frame, stereo_depth, road_mask, scene_seg):
        """
        Analyze road condition using all available cues.
        
        Returns:
            condition: 'DRY', 'WET', 'SNOW', 'ICE', 'UNKNOWN'
            confidence: 0.0 to 1.0
            factors: Dict of individual scores
        """
        # Get individual scores
        specularity = detect_wet_by_specularity(camera_frame, road_mask)
        depth_noise = detect_wet_by_depth_noise(stereo_depth, road_mask)
        brightness = detect_snow_by_brightness(camera_frame, road_mask, scene_seg)
        
        # Temporal smoothing (EMA)
        self.wet_ema = (1 - self.alpha) * self.wet_ema + self.alpha * max(specularity, depth_noise)
        self.snow_ema = (1 - self.alpha) * self.snow_ema + self.alpha * brightness
        
        # Decision logic
        if self.snow_ema > 0.6:
            condition = 'SNOW'
            confidence = self.snow_ema
        elif self.wet_ema > 0.5:
            condition = 'WET'
            confidence = self.wet_ema
        elif self.snow_ema < 0.2 and self.wet_ema < 0.3:
            condition = 'DRY'
            confidence = 1.0 - max(self.snow_ema, self.wet_ema)
        else:
            condition = 'UNKNOWN'
            confidence = 0.5
        
        # Ice detection (special case)
        # Ice often appears as very smooth wet surface with low noise
        # This is harder to detect - requires temperature data or slip detection
        if condition == 'WET' and depth_noise < 0.2:
            # Possibly ice (smooth but not noisy)
            condition = 'ICE'
            confidence = 0.6
        
        return {
            'condition': condition,
            'confidence': confidence,
            'factors': {
                'specularity': specularity,
                'depth_noise': depth_noise,
                'brightness': brightness,
                'wet_ema': self.wet_ema,
                'snow_ema': self.snow_ema
            }
        }
```

---

## 5. Integration with ELON

### 5.1 Speed Adjustment

```python
# In ELON module:

def apply_road_condition_adjustment(self, base_speed, rcd_result):
    """
    Adjust target speed based on road condition.
    """
    adjustments = {
        'DRY': 1.0,      # No reduction
        'WET': 0.8,      # 20% reduction
        'SNOW': 0.6,     # 40% reduction
        'ICE': 0.5,      # 50% reduction
        'UNKNOWN': 0.9   # 10% reduction (conservative)
    }
    
    factor = adjustments.get(rcd_result['condition'], 0.9)
    confidence = rcd_result['confidence']
    
    # Blend based on confidence
    # Low confidence = less adjustment
    effective_factor = 1.0 - (1.0 - factor) * confidence
    
    adjusted_speed = base_speed * effective_factor
    
    return adjusted_speed
```

### 5.2 VTSC Integration

```python
# Reduce lateral acceleration limits in wet/snow conditions:

condition_lat_limits = {
    'DRY': 2.0,   # m/s² (normal)
    'WET': 1.5,   # m/s² (conservative)
    'SNOW': 1.0,  # m/s² (very conservative)
    'ICE': 0.8    # m/s² (extreme caution)
}
```

---

## 6. Validation Strategy

### 6.1 Testing Approach

```
Phase 1: Data Collection (Shadow Mode)
    ├── Drive in various conditions
    ├── Log all RCD scores
    ├── Manual label actual conditions
    └── Tune thresholds

Phase 2: Validation
    ├── Dry road: Verify low wet/snow scores
    ├── Wet road: Verify high wet score
    ├── Snow: Verify high snow score
    └── False positive check (shadows, glare)

Phase 3: Integration
    ├── Connect to ELON for speed reduction
    ├── Add UI indicator for road condition
    └── Monitor driver feedback
```

### 6.2 Known Challenges

| Challenge | Mitigation |
|-----------|------------|
| **Shadows on road** | Use stereo depth to validate (shadows don't affect depth) |
| **Night driving** | Specularity detection still works (streetlights reflect) |
| **Wet at night** | Specularity more pronounced (easier to detect) |
| **Light snow vs dry** | Use brightness + temporal consistency |
| **Ice detection** | Hardest case - may need vehicle slip detection backup |

---

## 7. UI Integration

### 7.1 Visual Indicator

```
Road Condition Icon (bottom left of screen):

☀️  Dry     - No adjustment
💧  Wet     - 20% speed reduction
❄️  Snow    - 40% speed reduction
🧊  Ice     - 50% speed reduction
?   Unknown - 10% speed reduction
```

### 7.2 Alert System

```python
# Alert when condition changes
if rca.condition_changed and rca.confidence > 0.7:
    if rca.condition == 'WET':
        alert("Road appears wet - reducing speed")
    elif rca.condition == 'SNOW':
        alert("Snow detected - drive with caution")
    elif rca.condition == 'ICE':
        alert("Possible ice - extreme caution")
```

---

## 8. Summary: How RCD Knows

| Condition | How We Detect | Confidence |
|-----------|---------------|------------|
| **DRY** | Low specularity + low depth noise + dark color | High |
| **WET** | High specularity + high depth noise | Medium-High |
| **SNOW** | Very bright + SceneSeg terrain class | High |
| **ICE** | Smooth wet appearance + low depth noise | Low-Medium (hardest) |

**Key Point:** RCD combines multiple visual cues - no single sensor is perfect, but together they provide reliable detection.

---

## 9. Tracking Status

| Requirement | Status | Note |
|-------------|--------|------|
| Design Document | ✅ Complete | This document |
| Algorithm Implementation | ⏳ Pending | `rcd.py` module |
| Threshold Tuning | ⏳ Pending | Requires data collection |
| ELON Integration | ⏳ Pending | Speed adjustment |
| UI Indicators | ⏳ Pending | Visual alerts |
