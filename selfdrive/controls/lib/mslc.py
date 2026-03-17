"""
mslc.py - Map Speed Limit Controller (MSLC)

Adjusts target speed based on OSM speed limit data from MAPD.
Provides intelligent speed limit compliance with configurable offsets.

Reference: FrogPilot speed_limit_controller.py
"""

from openpilot.common.params import Params
from openpilot.common.realtime import DT_MDL
from openpilot.common.swaglog import cloudlog


class MSLC:
  """
  Map Speed Limit Controller
  
  Adjusts target speed based on OSM speed limit data from MAPD.
  """
  
  # State definitions
  STATE_DISABLED = 0
  STATE_NO_DATA = 1
  STATE_ACTIVE = 2
  STATE_OVERRIDDEN = 3
  
  # Constants
  LOOKAHEAD_DISTANCE = 500  # meters
  OVERRIDE_TIMEOUT = 10.0  # seconds
  TRANSITION_DISTANCE = 300  # meters for gradual speed changes

  # Alert: minimum km/h change to surface a speed-limit-change notification
  ALERT_CHANGE_THRESHOLD_KMH = 10
  
  def __init__(self):
    self.params = Params()
    self.enabled = False
    
    # User settings
    self.offset_percent = 5
    self.offset_fixed = 0
    
    # State
    self.state = self.STATE_DISABLED
    self.current_limit = None
    self.target_speed = None
    self.override_time = 0.0
    self.frame = 0

    # Alert tracking
    self._prev_limit: int | None = None
    self._alert_text: str = ""
    
    self._update_params()
  
  def _update_params(self):
    """Update parameters periodically."""
    self.enabled = self.params.get_bool("EOPMSLCEnabled")
    try:
      self.offset_percent = int(self.params.get("EOPMSLCOffsetPercent") or 5)
      self.offset_fixed = int(self.params.get("EOPMSLCOffsetFixed") or 0)
    except (ValueError, TypeError):
      self.offset_percent = 5
      self.offset_fixed = 0
      
  def _parse_speed_limit(self, maxspeed_tag):
    """Parse OSM maxspeed tag to km/h."""
    if maxspeed_tag is None:
      return None
    
    # Direct value: "60" or "60 km/h"
    if isinstance(maxspeed_tag, str):
      # Remove non-numeric suffix
      numeric_part = ''.join(c for c in maxspeed_tag if c.isdigit())
      if numeric_part:
        return int(numeric_part)
    elif isinstance(maxspeed_tag, (int, float)):
      return int(maxspeed_tag)
    
    return None
    
  def _get_speed_limit(self, map_data):
    """
    Extract speed limit from MAPD data.
    
    Returns:
      (current_limit, upcoming_limit, distance_to_change)
    """
    if not map_data:
      return None, None, float('inf')
      
    # Get current speed limit
    current_limit = None
    if hasattr(map_data, 'speedLimit') and map_data.speedLimit > 0:
      current_limit = int(map_data.speedLimit)
    
    # Get upcoming speed limit
    upcoming_limit = current_limit
    distance_to_change = float('inf')
    
    if hasattr(map_data, 'nextSpeedLimit') and map_data.nextSpeedLimit > 0:
      upcoming_limit = int(map_data.nextSpeedLimit)
      if hasattr(map_data, 'nextSpeedLimitDistance'):
        distance_to_change = float(map_data.nextSpeedLimitDistance)
    
    return current_limit, upcoming_limit, distance_to_change
    
  def _calculate_target(self, v_ego_kmh, current_limit, upcoming_limit, distance):
    """
    Calculate speed target with offset and lookahead.
    
    Args:
      v_ego_kmh: Current speed in km/h
      current_limit: Current speed limit in km/h
      upcoming_limit: Upcoming speed limit in km/h
      distance: Distance to upcoming limit in meters
      
    Returns:
      Target speed in km/h or None
    """
    if current_limit is None:
      return None
      
    # Apply user offset
    offset = current_limit * (self.offset_percent / 100.0)
    offset += self.offset_fixed
    
    target = current_limit + offset
    
    # Lookahead: start slowing for upcoming lower limit
    if upcoming_limit < current_limit and distance < self.LOOKAHEAD_DISTANCE:
      # Blend current and upcoming based on distance
      blend_factor = 1.0 - (distance / self.LOOKAHEAD_DISTANCE)
      blend_factor = max(0.0, min(1.0, blend_factor))
      
      upcoming_target = upcoming_limit + offset
      target = target * (1 - blend_factor) + upcoming_target * blend_factor
      
    # Don't suggest speed increase if already significantly above (user override)
    if v_ego_kmh > target + 10:
      return None
      
    return target
    
  def update(self, map_data, v_ego, driver_overriding, t):
    """
    Main update method.
    
    Args:
      map_data: MAPD output with speed limits
      v_ego: Current speed (m/s)
      driver_overriding: True if driver pressing gas
      t: Current time
      
    Returns:
      target_speed: Speed target (m/s) or None
      status: Current MSLC state
    """
    # Update params periodically
    if self.frame % int(1.0 / DT_MDL) == 0:
      self._update_params()
      
    if not self.enabled:
      return None, self.STATE_DISABLED
      
    # Check for driver override
    if driver_overriding and self.state == self.STATE_ACTIVE:
      self.state = self.STATE_OVERRIDDEN
      self.override_time = t
      
    # Clear override after timeout
    if self.state == self.STATE_OVERRIDDEN:
      if t - self.override_time > self.OVERRIDE_TIMEOUT:
        self.state = self.STATE_ACTIVE
        
    # Get speed limit from MAPD
    current_limit, upcoming_limit, distance = self._get_speed_limit(map_data)
    
    if current_limit is None:
      self.state = self.STATE_NO_DATA
      self.frame += 1
      return None, self.state
      
    self.current_limit = current_limit
    self.state = self.STATE_ACTIVE

    # Surface a speed-limit-change alert when the limit changes meaningfully
    if (self._prev_limit is not None
        and abs(current_limit - self._prev_limit) >= self.ALERT_CHANGE_THRESHOLD_KMH):
      direction = "▼" if current_limit < self._prev_limit else "▲"
      self._alert_text = f"Speed limit {direction} {current_limit} km/h"
      self.params.put_nonblocking("EOPMSLCAlert", self._alert_text)
      cloudlog.info(f"MSLC: {self._alert_text}")
    self._prev_limit = current_limit
    
    # Calculate target
    v_ego_kmh = v_ego * 3.6
    target_kmh = self._calculate_target(
      v_ego_kmh,
      current_limit,
      upcoming_limit,
      distance
    )
    
    if target_kmh is None:
      self.frame += 1
      return None, self.state
      
    self.target_speed = target_kmh / 3.6  # Convert to m/s
    
    self.frame += 1
    return self.target_speed, self.state
