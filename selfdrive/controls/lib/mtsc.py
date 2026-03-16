"""
mtsc.py - Map Turn Speed Control (MTSC)

Proactive speed reduction based on OSM curve data (250-500m range).
Complements VTSC which handles 0-250m range.

Reference: sunnypilot SmartCruiseControlMap + FrogPilot curve physics
"""

import numpy as np
from enum import Enum
from openpilot.common.realtime import DT_MDL
from openpilot.common.params import Params


class MTSCState(Enum):
  """MTSC operating states."""
  disabled = 0
  approaching = 1
  handover = 2  # Handing over to VTSC


class MTSC:
  """
  Map Turn Speed Controller
  
  Proactive speed reduction based on OSM curve data (250-500m range).
  Complements VTSC which handles 0-250m range.
  """
  
  # Range constants
  MTSC_MIN_DISTANCE = 250  # meters - start of VTSC range
  MTSC_MAX_DISTANCE = 500  # meters - max lookahead
  
  # Thresholds
  MIN_CURVATURE = 0.001  # 1/m - ignore straighter than this
  MAX_CURVATURE = 0.1    # 1/m - cap for safety
  
  def __init__(self):
    self.params = Params()
    self.enabled = False
    self.mapd_enabled = False
    
    # State
    self.state = MTSCState.disabled
    self.frame = 0
    
    # Current calculation
    self.v_target = 0.0
    self.curvature_ahead = 0.0
    self.distance_to_curve = float('inf')
    self.a_comfort = 1.8
    
    self._update_params()
    
  def _update_params(self):
    """Update parameters periodically."""
    self.enabled = self.params.get_bool("EOPMTSCEnabled")
    self.mapd_enabled = self.params.get_bool("EOPMapdEnabled")
    try:
      self.a_comfort = float(self.params.get("EOPTSCTargetLatAccel") or 1.8)
    except (ValueError, TypeError):
      self.a_comfort = 1.8
      
  def extract_upcoming_curvature(self, map_data, v_ego: float) -> list:
    """
    Extract upcoming curves from OSM map data.
    
    Args:
      map_data: MapD data message with OSM geometry
      v_ego: Current speed for time-based filtering
      
    Returns:
      List of (distance, curvature) tuples
    """
    if not map_data or not hasattr(map_data, 'upcomingCurvatureDEPRECATED'):
      return []
      
    curves = []
    for curve in map_data.upcomingCurvatureDEPRECATED:
      distance = curve.x  # Distance along path
      curvature = abs(curve.y)  # Curvature value
      
      # Filter to MTSC range
      if self.MTSC_MIN_DISTANCE <= distance <= self.MTSC_MAX_DISTANCE:
        # Cap curvature for safety
        curvature = np.clip(curvature, self.MIN_CURVATURE, self.MAX_CURVATURE)
        curves.append((distance, curvature))
        
    return curves
    
  def calculate_speed_target(self, curvature: float, a_comfort: float = 1.8) -> float:
    """
    Calculate target speed for given curvature.
    
    Args:
      curvature: Road curvature (1/m)
      a_comfort: Comfortable lateral acceleration (m/s²)
      
    Returns:
      Target speed (m/s)
    """
    if curvature < self.MIN_CURVATURE:
      return float('inf')  # No limit
      
    # v = sqrt(a / kappa)
    v_target = (a_comfort / curvature) ** 0.5
    
    return v_target
    
  def update_state_machine(self, has_upcoming_curve: bool, distance_to_curve: float):
    """Update MTSC state machine."""
    if self.state == MTSCState.disabled:
      if has_upcoming_curve and distance_to_curve > self.MTSC_MIN_DISTANCE:
        self.state = MTSCState.approaching
        
    elif self.state == MTSCState.approaching:
      if not has_upcoming_curve:
        self.state = MTSCState.disabled
      elif distance_to_curve <= self.MTSC_MIN_DISTANCE:
        self.state = MTSCState.handover
        
    elif self.state == MTSCState.handover:
      # VTSC takes over - return to disabled
      self.state = MTSCState.disabled
      
  def update(self, map_data, v_ego: float) -> dict:
    """
    Main update method.
    
    Args:
      map_data: MapD data message
      v_ego: Current speed
      
    Returns:
      Dict with v_target, state, is_active, handover_to_vtsc
    """
    # Update params periodically (once per second)
    if self.frame % int(1.0 / DT_MDL) == 0:
      self._update_params()
    
    # Check if MTSC should be active
    if not self.enabled or not self.mapd_enabled:
      self.state = MTSCState.disabled
      return {
        'v_target': None,
        'state': self.state.name,
        'is_active': False,
        'handover_to_vtsc': False,
        'curvature': 0.0,
        'distance': float('inf')
      }
      
    # Extract upcoming curves
    upcoming_curves = self.extract_upcoming_curvature(map_data, v_ego)
    
    if not upcoming_curves:
      self.update_state_machine(False, float('inf'))
      return {
        'v_target': None,
        'state': self.state.name,
        'is_active': False,
        'handover_to_vtsc': False,
        'curvature': 0.0,
        'distance': float('inf')
      }
      
    # Find most restrictive curve in range (highest curvature = lowest speed)
    most_restrictive = max(upcoming_curves, key=lambda x: x[1])
    distance, curvature = most_restrictive
    
    self.curvature_ahead = curvature
    self.distance_to_curve = distance
    
    # Calculate speed target
    self.v_target = self.calculate_speed_target(curvature, self.a_comfort)
    
    # Update state machine
    self.update_state_machine(True, distance)
    
    is_active = self.state == MTSCState.approaching
    handover = self.state == MTSCState.handover
    
    self.frame += 1
    
    return {
      'v_target': self.v_target if is_active else None,
      'state': self.state.name,
      'is_active': is_active,
      'handover_to_vtsc': handover,
      'curvature': self.curvature_ahead,
      'distance': self.distance_to_curve
    }
