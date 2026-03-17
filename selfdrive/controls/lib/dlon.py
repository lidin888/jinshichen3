"""
dlon.py - Dynamic Longitudinal Profile (DLON)

Manages longitudinal acceleration strategy, switching between comfortable
highway cruising ("Chill") and intelligent urban driving ("Experimental"/E2E).

Based on Sunnypilot DEC architecture with simplified trigger set.
"""

import time
from enum import Enum
from openpilot.common.realtime import DT_MDL
from openpilot.common.params import Params


class DLONMode(Enum):
  """DLON operating modes."""
  CHILL = "Chill"
  EXPERIMENTAL = "Experimental"
  AUTO = "Auto"


class DriveMode(Enum):
  """Internal drive mode state."""
  ACC = "acc"
  E2E = "blended"


class ModeTransitionManager:
  """Manages smooth transitions between driving modes with hysteresis."""
  
  def __init__(self):
    self.current_mode = DriveMode.ACC
    self.mode_confidence = {DriveMode.ACC: 1.0, DriveMode.E2E: 0.0}
    self.transition_timeout = 0
    self.mode_duration = 0
    self.emergency_override = False
    self.min_mode_duration = 10  # frames (~0.5s at 20Hz)
    
  def request_mode(self, mode: DriveMode, confidence: float = 1.0, emergency: bool = False):
    """Request mode transition with confidence and emergency override."""
    if emergency:
      self.emergency_override = True
      self.current_mode = mode
      self.transition_timeout = 15
      self.mode_duration = 0
      return
      
    # Update confidence for requested mode
    self.mode_confidence[mode] = min(1.0, self.mode_confidence[mode] + 0.1 * confidence)
    
    # Decay confidence for other modes
    for m in self.mode_confidence:
      if m != mode:
        self.mode_confidence[m] = max(0.0, self.mode_confidence[m] - 0.05)
        
    # Check minimum duration (prevent rapid switching)
    if self.mode_duration < self.min_mode_duration and not self.emergency_override:
      return
      
    # Hysteresis: higher threshold for mode changes, lower to maintain
    threshold = 0.6 if mode != self.current_mode else 0.3
    
    if self.mode_confidence[mode] > threshold:
      if mode != self.current_mode and self.transition_timeout == 0:
        self.transition_timeout = 15  # frames cooldown
        self.current_mode = mode
        self.mode_duration = 0
        
  def update(self):
    """Call every frame to update timing."""
    if self.transition_timeout > 0:
      self.transition_timeout -= 1
    self.mode_duration += 1
    
    # Clear emergency after duration
    if self.emergency_override and self.mode_duration > 20:
      self.emergency_override = False
        
    # Gradual confidence decay
    for mode in self.mode_confidence:
      self.mode_confidence[mode] *= 0.98
      
  def get_mode(self) -> DriveMode:
    return self.current_mode


class SmoothKalmanFilter:
  """Kalman filter with smoothing for stable trigger detection."""
  
  def __init__(self, measurement_noise=0.1, process_noise=0.01, smoothing_factor=0.85):
    self.R = measurement_noise
    self.Q = process_noise
    self.smoothing_factor = smoothing_factor
    self.x = 0.0
    self.P = 1.0
    self.confidence = 0.0
    self.initialized = False
    
  def add_data(self, measurement):
    if not self.initialized:
      self.x = measurement
      self.initialized = True
      return
        
    # Prediction
    self.P = self.P + self.Q
    
    # Update with smoothing
    K = self.P / (self.P + self.R)
    effective_K = K * (1.0 - self.smoothing_factor) + self.smoothing_factor * 0.1
    
    self.x = self.x + effective_K * (measurement - self.x)
    self.P = (1 - effective_K) * self.P
    
    # Confidence update
    if abs(measurement - self.x) < 0.1:
      self.confidence = min(1.0, self.confidence + 0.05)
    else:
      self.confidence = max(0.1, self.confidence - 0.02)
          
  def get_value(self):
    return self.x if self.initialized else 0.0
      
  def get_confidence(self):
    return self.confidence


class DLON:
  """
  Dynamic Longitudinal Profile Controller
  
  Dynamically switches between Chill (ACC) and Experimental (E2E) modes
  based on environmental triggers.
  """
  
  # Trigger thresholds
  LEAD_SLOW_VELOCITY_THRESHOLD = -5.0  # m/s (~18 km/h slower)
  LOW_SPEED_THRESHOLD = 20.0 / 3.6  # 20 km/h in m/s
  HIGHWAY_SPEED_THRESHOLD = 80.0 / 3.6  # 80 km/h
  TRAFFIC_LIGHT_THRESHOLD = 0.5  # Probability threshold
  STOP_SIGN_THRESHOLD = 0.5  # Probability threshold
  CURVE_LAT_ACC_THRESHOLD = 2.0  # m/s² - sharp curve
  
  def __init__(self):
    self.params = Params()
    self.mode = DLONMode.AUTO
    self.enabled = False
    self.last_param_update = 0
    
    # Mode manager
    self.mode_manager = ModeTransitionManager()
    
    # Filters for trigger stability
    self.lead_filter = SmoothKalmanFilter(measurement_noise=0.15)
    self.traffic_filter = SmoothKalmanFilter(measurement_noise=0.2)
    self.fcw_filter = SmoothKalmanFilter(measurement_noise=0.2)
    self.curve_filter = SmoothKalmanFilter(measurement_noise=0.15)
    
    # State
    self.frame = 0
    self._v_ego = 0.0
    self._has_lead_filtered = False
    self._has_traffic_control = False
    self._has_mpc_fcw = False
    self._in_sharp_curve = False
    
  def update_params(self):
    """Update parameters periodically (every 1 second)."""
    current_time = time.monotonic()
    if current_time - self.last_param_update >= 1.0:
      self.enabled = self.params.get_bool("EOPDLONEnabled")
      try:
        mode_str = self.params.get("EOPDLONMode")
        if mode_str == b"Chill":
          self.mode = DLONMode.CHILL
        elif mode_str == b"Experimental":
          self.mode = DLONMode.EXPERIMENTAL
        else:
          self.mode = DLONMode.AUTO
      except (ValueError, TypeError):
        self.mode = DLONMode.AUTO
      self.last_param_update = current_time
          
  def detect_traffic_control(self, model_v2) -> bool:
    """Detect traffic lights and stop signs from modelV2."""
    if not model_v2 or not hasattr(model_v2, 'meta'):
      return False
      
    # Check for traffic light detection
    traffic_prob = 0.0
    stop_prob = 0.0
    
    meta = model_v2.meta
    if hasattr(meta, 'trafficLightProbability'):
      traffic_prob = meta.trafficLightProbability
    if hasattr(meta, 'stopSignProbability'):
      stop_prob = meta.stopSignProbability
    
    return traffic_prob > self.TRAFFIC_LIGHT_THRESHOLD or stop_prob > self.STOP_SIGN_THRESHOLD
      
  def detect_slower_lead(self, radar_state, v_ego) -> bool:
    """Detect significantly slower lead vehicle."""
    if not radar_state or not radar_state.leadOne.status:
      return False
        
    delta_v = radar_state.leadOne.vLead - v_ego
    return delta_v < self.LEAD_SLOW_VELOCITY_THRESHOLD
      
  def detect_low_speed_scenario(self, v_ego, has_lead) -> bool:
    """Detect low-speed navigation scenario (empty intersection)."""
    return v_ego < self.LOW_SPEED_THRESHOLD and not has_lead
      
  def detect_turn_intent(self, car_state, v_ego) -> bool:
    """Detect turn signal at non-highway speeds."""
    if v_ego > self.HIGHWAY_SPEED_THRESHOLD:
      return False
        
    return car_state.leftBlinker or car_state.rightBlinker
    
  def detect_sharp_curve(self, model_v2, v_ego) -> bool:
    """Detect sharp curve ahead using lateral acceleration prediction."""
    if not model_v2 or not hasattr(model_v2, 'orientationRate'):
      return False
      
    if len(model_v2.orientationRate.z) < 5:
      return False
      
    # Calculate predicted lateral accel
    max_lat_acc = 0.0
    for i in range(min(10, len(model_v2.orientationRate.z))):
      rate = abs(model_v2.orientationRate.z[i])  # rad/s
      # Assume constant velocity for prediction
      lat_acc = v_ego * rate
      max_lat_acc = max(max_lat_acc, lat_acc)
      
    return max_lat_acc > self.CURVE_LAT_ACC_THRESHOLD
      
  def update(self, sm, mpc_crash_cnt: int = 0) -> dict:
    """
    Main update method.
    
    Args:
      sm: SubMaster with carState, modelV2, radarState
      mpc_crash_cnt: MPC FCW crash counter
        
    Returns:
      Dict with mode, e2e_enabled, triggers
    """
    self.update_params()
    
    # Skip if not enabled
    if not self.enabled:
      self.frame += 1
      return {
        'mode': 'Disabled',
        'e2e_enabled': False,
        'internal_mode': DriveMode.ACC.value,
        'triggers': {},
        'confidences': {}
      }
    
    CS = sm['carState']
    model_v2 = sm['modelV2']
    radar_state = sm['radarState'] if 'radarState' in sm.valid else None
    
    self._v_ego = CS.vEgo
    
    # Update filters
    has_lead = radar_state.leadOne.status if radar_state else False
    self.lead_filter.add_data(float(has_lead))
    self._has_lead_filtered = self.lead_filter.get_value() > 0.5
    
    has_traffic = self.detect_traffic_control(model_v2)
    self.traffic_filter.add_data(float(has_traffic))
    self._has_traffic_control = self.traffic_filter.get_value() > 0.5
    
    self.fcw_filter.add_data(float(mpc_crash_cnt > 0))
    self._has_mpc_fcw = self.fcw_filter.get_value() > 0.5
    
    in_curve = self.detect_sharp_curve(model_v2, self._v_ego)
    self.curve_filter.add_data(float(in_curve))
    self._in_sharp_curve = self.curve_filter.get_value() > 0.5
    
    # Determine if E2E should be active
    if self.mode == DLONMode.CHILL:
      use_e2e = False
    elif self.mode == DLONMode.EXPERIMENTAL:
      use_e2e = True
    else:  # AUTO mode
      use_e2e = self._evaluate_auto_mode(CS, model_v2, radar_state)
        
    # Update mode manager
    requested_mode = DriveMode.E2E if use_e2e else DriveMode.ACC
    confidence = self._calculate_confidence()
    emergency = self._has_mpc_fcw
    
    self.mode_manager.request_mode(requested_mode, confidence, emergency)
    self.mode_manager.update()
    
    final_mode = self.mode_manager.get_mode()
    is_e2e = final_mode == DriveMode.E2E
    
    self.frame += 1
    
    return {
      'mode': self.mode.value,
      'e2e_enabled': is_e2e,
      'internal_mode': final_mode.value,
      'triggers': {
        'traffic_control': self._has_traffic_control,
        'slower_lead': self.detect_slower_lead(radar_state, self._v_ego),
        'low_speed': self.detect_low_speed_scenario(self._v_ego, has_lead),
        'turn_intent': self.detect_turn_intent(CS, self._v_ego),
        'sharp_curve': self._in_sharp_curve,
        'mpc_fcw': self._has_mpc_fcw
      },
      'confidences': {
        'lead': round(self.lead_filter.get_confidence(), 3),
        'traffic': round(self.traffic_filter.get_confidence(), 3),
        'fcw': round(self.fcw_filter.get_confidence(), 3),
        'curve': round(self.curve_filter.get_confidence(), 3)
      }
    }
        
  def _evaluate_auto_mode(self, CS, model_v2, radar_state) -> bool:
    """Evaluate if E2E should be active in AUTO mode."""
    # Emergency: highest priority
    if self._has_mpc_fcw:
      return True
        
    # High priority triggers
    if self._has_traffic_control:
      return True
        
    if self.detect_slower_lead(radar_state, self._v_ego):
      return True
        
    # Medium priority triggers
    if self.detect_low_speed_scenario(self._v_ego, radar_state.leadOne.status if radar_state else False):
      return True
        
    if self.detect_turn_intent(CS, self._v_ego):
      return True
      
    # Lower priority: sharp curves
    if self._in_sharp_curve:
      return True
        
    return False
        
  def _calculate_confidence(self) -> float:
    """Calculate overall confidence for mode decision."""
    confidences = []
    
    if self._has_traffic_control:
      confidences.append(self.traffic_filter.get_confidence())
    if self._has_mpc_fcw:
      confidences.append(self.fcw_filter.get_confidence())
    if self._in_sharp_curve:
      confidences.append(self.curve_filter.get_confidence())
      
    # Lead confidence is always relevant if present
    if self._has_lead_filtered:
      confidences.append(self.lead_filter.get_confidence())
      
    return max(confidences) if confidences else 0.5
    
  def get_debug_dict(self):
    """Return debug info as dictionary for logging."""
    return {
      'enabled': self.enabled,
      'mode': self.mode.value,
      'internal_mode': self.mode_manager.get_mode().value,
      'frame': self.frame,
      'v_ego': round(self._v_ego, 2),
      'triggers': {
        'has_lead': self._has_lead_filtered,
        'traffic_control': self._has_traffic_control,
        'mpc_fcw': self._has_mpc_fcw,
        'sharp_curve': self._in_sharp_curve
      }
    }
