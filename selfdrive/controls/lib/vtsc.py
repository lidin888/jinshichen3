"""
vtsc.py - Vision Turn Speed Control (VTSC)

Proactively reduces vehicle speed before entering curves by predicting
lateral acceleration based on the vision model's path curvature.

Operates in the 0-250m range using modelV2 path data.
"""

import numpy as np
from enum import Enum
from openpilot.common.filter_simple import FirstOrderFilter
from openpilot.common.params import Params
from openpilot.common.realtime import DT_MDL


class VTSCState(Enum):
  """VTSC state machine states."""
  disabled = 0
  enabled = 1
  entering = 2
  turning = 3
  leaving = 4


# Thresholds for state transitions
ENTERING_PRED_LAT_ACC_TH = 1.3  # m/s² - Enter entering state
TURNING_LAT_ACC_TH = 1.6  # m/s² - Enter turning state
LEAVING_LAT_ACC_TH = 1.3  # m/s² - Exit turning state
ENABLED_LAT_ACC_TH = 1.1  # m/s² - Return to enabled from leaving

MIN_VELOCITY = 5.0  # m/s - Minimum speed for VTSC to operate
CURVATURE_RANGE = (0.001, 0.1)  # 1/m - Valid curvature range

# Self-calibration constants
CAL_FILTER_TC       = 300.0   # 5-min time constant for slow learning
CAL_MIN_SAMPLES     = 50      # samples before calibrated value is trusted
CAL_DEFAULT_LAT_ACC = 1.8     # m/s² — initial (and fallback) target
CAL_MIN_LAT_ACC     = 1.2     # m/s² — safety floor
CAL_MAX_LAT_ACC     = 2.5     # m/s² — comfort ceiling
CAL_PARAM_KEY       = "EOPTSCTargetLatAccel"
CAL_WRITE_EVERY_S   = 30.0    # write to Params at most every 30 s


class VTSC:
  """
  Vision Turn Speed Control.
  
  Predicts curve entry and proactively reduces speed for comfortable
  lateral acceleration based on vision model path curvature.
  """
  
  def __init__(self):
    self.params = Params()
    self.state = VTSCState.disabled
    self.max_pred_lat_acc = 0.0
    self.current_lat_acc = 0.0
    self.v_target = 0.0

    # Self-calibration: learn comfortable lat accel from actual turning behaviour
    seed = self._load_cal_seed()
    self._cal_filter   = FirstOrderFilter(seed, CAL_FILTER_TC, DT_MDL)
    self._cal_samples  = 0
    self._cal_last_write = 0.0
    
  def _calculate_lateral_acceleration(self, v_ego, model_v2):
    """
    Calculate current and predicted lateral acceleration.
    
    Args:
      v_ego: Current ego velocity (m/s)
      model_v2: modelV2 cereal message
      
    Returns:
      (current_lat_acc, max_pred_lat_acc)
    """
    if not model_v2 or not hasattr(model_v2, 'orientationRate'):
      return 0.0, 0.0
    
    # Current lateral acceleration from steering
    # a_lat = v² * curvature (approximation)
    # Use orientation rate z as proxy for curvature
    if len(model_v2.orientationRate.z) > 0:
      current_rate = abs(model_v2.orientationRate.z[0])  # rad/s
      self.current_lat_acc = v_ego * current_rate
    else:
      self.current_lat_acc = 0.0
    
    # Predicted lateral acceleration from path
    # Look ahead in the path for upcoming curves
    if (len(model_v2.orientationRate.z) >= 10 and 
        len(model_v2.velocity.x) >= 10):
      
      # Calculate predicted lateral accel along path
      # a_lat = v * yaw_rate (since yaw_rate = v * curvature)
      rates = np.abs(model_v2.orientationRate.z[:10])  # rad/s
      velocities = model_v2.velocity.x[:10]  # m/s
      
      # Filter valid predictions
      valid_mask = velocities > 1.0  # Need some velocity
      if np.any(valid_mask):
        pred_lat_accels = rates[valid_mask] * velocities[valid_mask]
        # Use 97th percentile for conservative prediction
        self.max_pred_lat_acc = np.percentile(pred_lat_accels, 97)
      else:
        self.max_pred_lat_acc = 0.0
    else:
      self.max_pred_lat_acc = 0.0
    
    return self.current_lat_acc, self.max_pred_lat_acc
  
  def _update_state_machine(self, enabled, v_ego):
    """
    Update VTSC state machine based on current conditions.
    
    Args:
      enabled: Whether VTSC is enabled via parameter
      v_ego: Current ego velocity (m/s)
    """
    if not enabled or v_ego < MIN_VELOCITY:
      self.state = VTSCState.disabled
      return
    
    # State transitions
    if self.state == VTSCState.disabled:
      if enabled and v_ego >= MIN_VELOCITY:
        self.state = VTSCState.enabled
    
    elif self.state == VTSCState.enabled:
      # Check if approaching a curve
      if self.max_pred_lat_acc >= ENTERING_PRED_LAT_ACC_TH:
        self.state = VTSCState.entering
    
    elif self.state == VTSCState.entering:
      # Check if we're now in the curve
      if self.current_lat_acc >= TURNING_LAT_ACC_TH:
        self.state = VTSCState.turning
      # Or if curve passed without entering
      elif self.max_pred_lat_acc < ENTERING_PRED_LAT_ACC_TH:
        self.state = VTSCState.enabled
    
    elif self.state == VTSCState.turning:
      # Check if exiting the curve
      if self.current_lat_acc <= LEAVING_LAT_ACC_TH:
        self.state = VTSCState.leaving
    
    elif self.state == VTSCState.leaving:
      # Return to enabled when lateral accel drops enough
      if self.current_lat_acc < ENABLED_LAT_ACC_TH:
        self.state = VTSCState.enabled
  
  def _calculate_speed_target(self, v_ego, a_comfort):
    """
    Calculate target speed for comfortable lateral acceleration.
    
    Formula: v_max = sqrt(a_comfort / kappa)
    where kappa = max_pred_lat_acc / v_ego²
    
    Args:
      v_ego: Current ego velocity (m/s)
      a_comfort: Comfortable lateral acceleration (m/s²)
      
    Returns:
      Target velocity (m/s) or None if no limiting needed
    """
    if self.max_pred_lat_acc <= 0.1:
      return None
    
    # Calculate curvature from predicted lateral accel
    # a_lat = v² * kappa  =>  kappa = a_lat / v²
    kappa = self.max_pred_lat_acc / (v_ego ** 2)
    
    # Clamp curvature to valid range
    kappa = np.clip(kappa, CURVATURE_RANGE[0], CURVATURE_RANGE[1])
    
    # Calculate max speed for this curvature
    # v_max = sqrt(a_comfort / kappa)
    v_target = np.sqrt(a_comfort / kappa)
    
    return v_target
  
  def _load_cal_seed(self) -> float:
    """Read the last saved target lat accel from Params."""
    try:
      val = self.params.get(CAL_PARAM_KEY)
      if val:
        return float(min(max(float(val), CAL_MIN_LAT_ACC), CAL_MAX_LAT_ACC))
    except Exception:
      pass
    return CAL_DEFAULT_LAT_ACC

  def _calibrate(self, observed_lat_acc: float):
    """
    Feed the self-calibration filter with the peak lateral accel the driver
    accepted without disengaging.  After CAL_MIN_SAMPLES ticks in a turning
    state we trust the result and persist it.
    """
    import time
    if observed_lat_acc < 0.5:
      return

    # Clamp and update slow filter
    clamped = min(max(observed_lat_acc, CAL_MIN_LAT_ACC), CAL_MAX_LAT_ACC)
    self._cal_filter.update(clamped)
    self._cal_samples += 1

    if self._cal_samples >= CAL_MIN_SAMPLES:
      now = time.monotonic()
      if now - self._cal_last_write > CAL_WRITE_EVERY_S:
        self.params.put_nonblocking(CAL_PARAM_KEY, str(round(self._cal_filter.x, 3)))
        self._cal_last_write = now

  def update(self, v_ego, model_v2):
    """
    Update VTSC and return speed limit.
    
    Args:
      v_ego: Current ego velocity (m/s)
      model_v2: modelV2 cereal message
      
    Returns:
      (v_target, state) where:
        - v_target: Target velocity (m/s) or None if no limit
        - state: Current VTSCState
    """
    # Check if VTSC is enabled
    enabled = self.params.get_bool("EOPVTSCEnabled")
    
    # Use calibrated threshold; fall back to saved/default if not yet calibrated
    if self._cal_samples >= CAL_MIN_SAMPLES:
      a_comfort = min(max(self._cal_filter.x, CAL_MIN_LAT_ACC), CAL_MAX_LAT_ACC)
    else:
      try:
        a_comfort = float(self.params.get("EOPTSCTargetLatAccel") or CAL_DEFAULT_LAT_ACC)
      except (ValueError, TypeError):
        a_comfort = CAL_DEFAULT_LAT_ACC

    # Calculate lateral accelerations
    self._calculate_lateral_acceleration(v_ego, model_v2)

    # Update state machine
    self._update_state_machine(enabled, v_ego)

    # Calculate speed target if in entering or turning state
    if self.state in (VTSCState.entering, VTSCState.turning):
      self.v_target = self._calculate_speed_target(v_ego, a_comfort)
      # Feed calibration with observed peak lat accel while actively turning
      self._calibrate(self.current_lat_acc)
    else:
      self.v_target = None

    return self.v_target, self.state
