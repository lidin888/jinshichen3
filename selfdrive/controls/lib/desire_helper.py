import time
from cereal import log
from openpilot.common.constants import CV
from openpilot.common.realtime import DT_MDL
from openpilot.common.params import Params

LaneChangeState = log.LaneChangeState
LaneChangeDirection = log.LaneChangeDirection

LANE_CHANGE_SPEED_MIN = 20 * CV.MPH_TO_MS
LANE_CHANGE_TIME_MAX = 10.

# EOP: LCA Constants
MIN_TIME_GAP = 2.0  # seconds - minimum TTC for safe gap
MIN_LANE_WIDTH = 2.5  # meters - minimum lane width for safe change
FAST_APPROACH_THRESHOLD = -10.0  # m/s (36 km/h faster)


DESIRES = {
  LaneChangeDirection.none: {
    LaneChangeState.off: log.Desire.none,
    LaneChangeState.preLaneChange: log.Desire.none,
    LaneChangeState.laneChangeStarting: log.Desire.none,
    LaneChangeState.laneChangeFinishing: log.Desire.none,
  },
  LaneChangeDirection.left: {
    LaneChangeState.off: log.Desire.none,
    LaneChangeState.preLaneChange: log.Desire.none,
    LaneChangeState.laneChangeStarting: log.Desire.laneChangeLeft,
    LaneChangeState.laneChangeFinishing: log.Desire.laneChangeLeft,
  },
  LaneChangeDirection.right: {
    LaneChangeState.off: log.Desire.none,
    LaneChangeState.preLaneChange: log.Desire.none,
    LaneChangeState.laneChangeStarting: log.Desire.laneChangeRight,
    LaneChangeState.laneChangeFinishing: log.Desire.laneChangeRight,
  },
}


class DesireHelper:
  def __init__(self):
    self.lane_change_state = LaneChangeState.off
    self.lane_change_direction = LaneChangeDirection.none
    self.lane_change_timer = 0.0
    self.lane_change_ll_prob = 1.0
    self.keep_pulse_timer = 0.0
    self.prev_one_blinker = False
    self.desire = log.Desire.none
    
    # EOP: LCA (Lane Change Assist) parameters
    self.params = Params()
    self.lane_change_delay_timer = 0.0
    self.lane_change_delay_start = 0.0
    self.lca_enabled = False
    self.auto_lane_change = False
    self.lane_change_delay = 1.0
    self.gap_eval_enabled = False
    self.lane_width_check_enabled = False
    self.min_lane_width = MIN_LANE_WIDTH

  def _load_params(self):
    """Load EOP LCA parameters."""
    self.lca_enabled = self.params.get_bool("EOPLCAControllerEnabled")
    self.auto_lane_change = self.params.get_bool("EOPAutoLaneChange")
    self.gap_eval_enabled = self.params.get_bool("EOPLCAGapEvalEnabled")
    self.lane_width_check_enabled = self.params.get_bool("EOPLCALaneWidthEnabled")
    try:
      self.lane_change_delay = float(self.params.get("EOPLaneChangeDelay") or 1.0)
      self.min_lane_width = float(self.params.get("EOPMinimumLaneWidth") or MIN_LANE_WIDTH)
    except (ValueError, TypeError):
      self.lane_change_delay = 1.0
      self.min_lane_width = MIN_LANE_WIDTH

  def _evaluate_gap(self, radar_state, direction: str, v_ego: float) -> tuple[bool, float]:
    """
    EOP: Evaluate if gap is safe for lane change using TTC-based calculation.
    
    Args:
      radar_state: Radar data with lead information
      direction: 'left' or 'right'
      v_ego: Current ego speed (m/s)
      
    Returns:
      (is_safe, confidence) tuple
    """
    if not radar_state:
      return True, 1.0  # No radar data, assume safe
      
    # Get adjacent leads based on direction
    # Note: This uses radarState.leads which may not have adjacent info
    # In a full implementation, we'd use radarState.adjacentLeftLeads/RightLeads
    adjacent_leads = []
    
    # Check all leads for adjacency (simplified approach)
    for lead in [radar_state.leadOne, radar_state.leadTwo]:
      if not lead.status:
        continue
        
      # Estimate if lead is in adjacent lane based on yRel (lateral distance)
      # yRel < 0 means lead is to the left of ego
      if direction == 'left' and lead.yRel < -1.5:  # Lead is to the left
        adjacent_leads.append(lead)
      elif direction == 'right' and lead.yRel > 1.5:  # Lead is to the right
        adjacent_leads.append(lead)
    
    # No adjacent leads detected
    if not adjacent_leads:
      return True, 1.0
      
    # Evaluate each adjacent lead
    for lead in adjacent_leads:
      distance = lead.dRel  # Longitudinal distance
      relative_v = lead.vRel  # Relative velocity (negative means approaching)
      
      # Check for fast-approaching vehicle
      if relative_v < FAST_APPROACH_THRESHOLD:
        return False, 0.0
        
      # Calculate time to collision (TTC)
      if relative_v < 0:  # Lead is approaching
        time_to_collision = distance / abs(relative_v)
        if time_to_collision < MIN_TIME_GAP:
          return False, 0.0
      else:
        # Lead moving away or same speed - check minimum distance
        if distance < 10.0:  # 10m minimum
          return False, 0.3
          
    return True, 1.0

  def _validate_lane_width(self, model_v2, direction: str) -> bool:
    """
    EOP: Validate target lane width is sufficient for safe lane change.
    
    FrogPilot-style lane width calculation using lane lines and road edges.
    
    Args:
      model_v2: ModelV2 message with lane lines and road edges
      direction: 'left' or 'right'
      
    Returns:
      True if lane width >= minimum, False otherwise
    """
    if not model_v2:
      return True  # No model data, assume safe
      
    try:
      if direction == 'left':
        # Left lane: between left inner lane line and left outer lane line
        # Or between left inner lane line and left road edge
        if (len(model_v2.laneLines) > 1 and 
            hasattr(model_v2.laneLines[0], 'y') and 
            hasattr(model_v2.laneLines[1], 'y')):
          outer_y = model_v2.laneLines[0].y[0] if len(model_v2.laneLines[0].y) > 0 else 0
          inner_y = model_v2.laneLines[1].y[0] if len(model_v2.laneLines[1].y) > 0 else 0
          width_from_lines = abs(outer_y - inner_y)
        else:
          width_from_lines = 0
          
        # Alternative: width to road edge
        if (len(model_v2.roadEdges) > 0 and 
            hasattr(model_v2.roadEdges[0], 'y') and 
            hasattr(model_v2.laneLines[1], 'y')):
          edge_y = model_v2.roadEdges[0].y[0] if len(model_v2.roadEdges[0].y) > 0 else 0
          inner_y = model_v2.laneLines[1].y[0] if len(model_v2.laneLines[1].y) > 0 else 0
          width_to_edge = abs(edge_y - inner_y)
        else:
          width_to_edge = 0
          
      else:  # direction == 'right'
        # Right lane: between right inner and right outer lane lines
        if (len(model_v2.laneLines) > 3 and 
            hasattr(model_v2.laneLines[2], 'y') and 
            hasattr(model_v2.laneLines[3], 'y')):
          inner_y = model_v2.laneLines[2].y[0] if len(model_v2.laneLines[2].y) > 0 else 0
          outer_y = model_v2.laneLines[3].y[0] if len(model_v2.laneLines[3].y) > 0 else 0
          width_from_lines = abs(outer_y - inner_y)
        else:
          width_from_lines = 0
          
        # Alternative: width to road edge
        if (len(model_v2.roadEdges) > 1 and 
            hasattr(model_v2.roadEdges[1], 'y') and 
            hasattr(model_v2.laneLines[2], 'y')):
          edge_y = model_v2.roadEdges[1].y[0] if len(model_v2.roadEdges[1].y) > 0 else 0
          inner_y = model_v2.laneLines[2].y[0] if len(model_v2.laneLines[2].y) > 0 else 0
          width_to_edge = abs(edge_y - inner_y)
        else:
          width_to_edge = 0
      
      # Use wider of the two estimates
      lane_width = max(width_from_lines, width_to_edge)
      
      return lane_width >= self.min_lane_width
      
    except (IndexError, AttributeError, TypeError):
      # If calculation fails, assume safe
      return True

  def update(self, carstate, lateral_active, lane_change_prob, model_v2=None, radar_state=None):
    # Load EOP parameters
    self._load_params()
    
    v_ego = carstate.vEgo
    one_blinker = carstate.leftBlinker != carstate.rightBlinker
    below_lane_change_speed = v_ego < LANE_CHANGE_SPEED_MIN

    if not lateral_active or self.lane_change_timer > LANE_CHANGE_TIME_MAX:
      self.lane_change_state = LaneChangeState.off
      self.lane_change_direction = LaneChangeDirection.none
    else:
      # LaneChangeState.off
      if self.lane_change_state == LaneChangeState.off and one_blinker and not self.prev_one_blinker and not below_lane_change_speed:
        self.lane_change_state = LaneChangeState.preLaneChange
        self.lane_change_ll_prob = 1.0

      # LaneChangeState.preLaneChange
      elif self.lane_change_state == LaneChangeState.preLaneChange:
        # Set lane change direction
        self.lane_change_direction = LaneChangeDirection.left if \
          carstate.leftBlinker else LaneChangeDirection.right

        torque_applied = carstate.steeringPressed and \
                         ((carstate.steeringTorque > 0 and self.lane_change_direction == LaneChangeDirection.left) or
                          (carstate.steeringTorque < 0 and self.lane_change_direction == LaneChangeDirection.right))

        blindspot_detected = ((carstate.leftBlindspot and self.lane_change_direction == LaneChangeDirection.left) or
                              (carstate.rightBlindspot and self.lane_change_direction == LaneChangeDirection.right))

        if not one_blinker or below_lane_change_speed:
          self.lane_change_state = LaneChangeState.off
          self.lane_change_direction = LaneChangeDirection.none
          self.lane_change_delay_timer = 0.0
          self.lane_change_delay_start = 0.0
        else:
          # EOP: Check if lane change should start
          # Support both torque-based (stock) and nudgeless (EOP Auto Lane Change) modes
          should_start = torque_applied and not blindspot_detected
          
          if self.lca_enabled and self.auto_lane_change and not blindspot_detected:
            # EOP: Nudgeless mode - start after delay timer
            if self.lane_change_delay_start == 0.0:
              self.lane_change_delay_start = time.monotonic()
            elapsed = time.monotonic() - self.lane_change_delay_start
            if elapsed >= self.lane_change_delay:
              should_start = True
          
          # EOP: Gap evaluation (if enabled)
          if should_start and self.gap_eval_enabled and radar_state is not None:
            direction_str = 'left' if self.lane_change_direction == LaneChangeDirection.left else 'right'
            gap_safe, gap_confidence = self._evaluate_gap(radar_state, direction_str, v_ego)
            if not gap_safe:
              should_start = False
              
          # EOP: Lane width validation (if enabled)
          if should_start and self.lane_width_check_enabled and model_v2 is not None:
            direction_str = 'left' if self.lane_change_direction == LaneChangeDirection.left else 'right'
            if not self._validate_lane_width(model_v2, direction_str):
              should_start = False
          
          if should_start:
            self.lane_change_state = LaneChangeState.laneChangeStarting
            self.lane_change_delay_timer = 0.0
            self.lane_change_delay_start = 0.0

      # LaneChangeState.laneChangeStarting
      elif self.lane_change_state == LaneChangeState.laneChangeStarting:
        # fade out over .5s
        self.lane_change_ll_prob = max(self.lane_change_ll_prob - 2 * DT_MDL, 0.0)

        # 98% certainty
        if lane_change_prob < 0.02 and self.lane_change_ll_prob < 0.01:
          self.lane_change_state = LaneChangeState.laneChangeFinishing

      # LaneChangeState.laneChangeFinishing
      elif self.lane_change_state == LaneChangeState.laneChangeFinishing:
        # fade in laneline over 1s
        self.lane_change_ll_prob = min(self.lane_change_ll_prob + DT_MDL, 1.0)

        if self.lane_change_ll_prob > 0.99:
          self.lane_change_direction = LaneChangeDirection.none
          if one_blinker:
            self.lane_change_state = LaneChangeState.preLaneChange
          else:
            self.lane_change_state = LaneChangeState.off

    if self.lane_change_state in (LaneChangeState.off, LaneChangeState.preLaneChange):
      self.lane_change_timer = 0.0
    else:
      self.lane_change_timer += DT_MDL

    self.prev_one_blinker = one_blinker

    self.desire = DESIRES[self.lane_change_direction][self.lane_change_state]

    # Send keep pulse once per second during LaneChangeStart.preLaneChange
    if self.lane_change_state in (LaneChangeState.off, LaneChangeState.laneChangeStarting):
      self.keep_pulse_timer = 0.0
    elif self.lane_change_state == LaneChangeState.preLaneChange:
      self.keep_pulse_timer += DT_MDL
      if self.keep_pulse_timer > 1.0:
        self.keep_pulse_timer = 0.0
      elif self.desire in (log.Desire.keepLeft, log.Desire.keepRight):
        self.desire = log.Desire.none
