import time
import numpy as np
from cereal import car
from openpilot.common.realtime import DT_CTRL
from openpilot.selfdrive.controls.lib.drive_helpers import CONTROL_N
from openpilot.common.pid import PIDController
from openpilot.selfdrive.modeld.constants import ModelConstants
from openpilot.common.params import Params

CONTROL_N_T_IDX = ModelConstants.T_IDXS[:CONTROL_N]

LongCtrlState = car.CarControl.Actuators.LongControlState

# TJA Constants
TJA_VELOCITY_THRESHOLD = 5.0  # m/s (~18 km/h)
TJA_RAMP_DURATION = 2.0  # seconds
TJA_MIN_ACCEL = 0.25  # m/s²
TJA_MAX_ACCEL = 1.2  # m/s²


def long_control_state_trans(CP, active, long_control_state, v_ego,
                             should_stop, brake_pressed, cruise_standstill):
  stopping_condition = should_stop
  starting_condition = (not should_stop and
                        not cruise_standstill and
                        not brake_pressed)
  started_condition = v_ego > CP.vEgoStarting

  if not active:
    long_control_state = LongCtrlState.off

  else:
    if long_control_state == LongCtrlState.off:
      if not starting_condition:
        long_control_state = LongCtrlState.stopping
      else:
        if starting_condition and CP.startingState:
          long_control_state = LongCtrlState.starting
        else:
          long_control_state = LongCtrlState.pid

    elif long_control_state == LongCtrlState.stopping:
      if starting_condition and CP.startingState:
        long_control_state = LongCtrlState.starting
      elif starting_condition:
        long_control_state = LongCtrlState.pid

    elif long_control_state in [LongCtrlState.starting, LongCtrlState.pid]:
      if stopping_condition:
        long_control_state = LongCtrlState.stopping
      elif started_condition:
        long_control_state = LongCtrlState.pid
  return long_control_state


class LongControl:
  def __init__(self, CP):
    self.CP = CP
    self.long_control_state = LongCtrlState.off
    self.pid = PIDController((CP.longitudinalTuning.kpBP, CP.longitudinalTuning.kpV),
                             (CP.longitudinalTuning.kiBP, CP.longitudinalTuning.kiV),
                             k_f=CP.longitudinalTuning.kf, rate=1 / DT_CTRL)
    self.last_output_accel = 0.0
    
    # EOP: TJA (Traffic Jam Assist) state
    self.params = Params()
    self.tja_start_time = 0.0

  def reset(self):
    self.pid.reset()

  def _apply_tja_ramp(self, a_target, v_ego, long_control_state):
    """
    Apply Traffic Jam Assist smooth acceleration ramp.
    
    TJA provides smooth acceleration from standstill in stop-and-go traffic
    by limiting acceleration to a progressive ramp (0.25→1.2 m/s² over 2s).
    
    Args:
      a_target: Target acceleration from planner
      v_ego: Current ego velocity (m/s)
      long_control_state: Current longitudinal control state
      
    Returns:
      Acceleration with TJA ramp applied (if enabled and conditions met)
    """
    # Check if TJA is enabled
    if not self.params.get_bool("EOPTJAEnabled"):
      return a_target
    
    # Only apply in starting state and below velocity threshold
    if long_control_state != LongCtrlState.starting or v_ego >= TJA_VELOCITY_THRESHOLD:
      self.tja_start_time = 0.0
      return a_target
    
    # Initialize start time when entering starting state
    if self.tja_start_time == 0.0:
      self.tja_start_time = time.monotonic()
    
    # Bypass TJA for braking (safety)
    if a_target < 0:
      return a_target
    
    # Calculate ramp progress
    t_since_start = time.monotonic() - self.tja_start_time
    ramp_progress = min(1.0, t_since_start / TJA_RAMP_DURATION)
    
    # Apply linear ramp: 0.25 → 1.2 m/s² over 2 seconds
    a_cap = TJA_MIN_ACCEL + (TJA_MAX_ACCEL - TJA_MIN_ACCEL) * ramp_progress
    
    return min(a_target, a_cap)

  def update(self, active, CS, a_target, should_stop, accel_limits):
    """Update longitudinal control. This updates the state machine and runs a PID loop"""
    self.pid.neg_limit = accel_limits[0]
    self.pid.pos_limit = accel_limits[1]

    self.long_control_state = long_control_state_trans(self.CP, active, self.long_control_state, CS.vEgo,
                                                       should_stop, CS.brakePressed,
                                                       CS.cruiseState.standstill)
    if self.long_control_state == LongCtrlState.off:
      self.reset()
      output_accel = 0.
      self.tja_start_time = 0.0

    elif self.long_control_state == LongCtrlState.stopping:
      output_accel = self.last_output_accel
      if output_accel > self.CP.stopAccel:
        output_accel = min(output_accel, 0.0)
        output_accel -= self.CP.stoppingDecelRate * DT_CTRL
      self.reset()
      self.tja_start_time = 0.0

    elif self.long_control_state == LongCtrlState.starting:
      # EOP: Apply TJA smooth acceleration ramp
      output_accel = self._apply_tja_ramp(a_target, CS.vEgo, self.long_control_state)
      self.reset()

    else:  # LongCtrlState.pid
      error = a_target - CS.aEgo
      output_accel = self.pid.update(error, speed=CS.vEgo,
                                     feedforward=a_target)
      self.tja_start_time = 0.0

    self.last_output_accel = np.clip(output_accel, accel_limits[0], accel_limits[1])
    return self.last_output_accel
