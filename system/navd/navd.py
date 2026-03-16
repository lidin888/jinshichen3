#!/usr/bin/env python3
"""
navdd.py - Navigation Daemon

Receives navigation data via BLE from mobile device and publishes
cereal messages for consumption by other EOP components.

BLE GATT Service: EOP Navigation Service
Characteristics:
- NAV_ROUTE: Route polyline (lat/lon array)
- NAV_INSTRUCTION: Current maneuver
- NAV_HEARTBEAT: Alive timestamp
- NAV_STATUS: Connection status

Reference: NAVD.md design document
"""

import time
import json
import math
from typing import Optional, Dict, Any
from dataclasses import dataclass, field
from enum import Enum

import cereal.messaging as messaging
from cereal import log
from openpilot.common.realtime import Ratekeeper
from openpilot.common.params import Params
from openpilot.common.swaglog import cloudlog


class NavInstructionType(Enum):
    """Navigation instruction types."""
    turn_left = "turn_left"
    turn_right = "turn_right"
    turn_sharp_left = "turn_sharp_left"
    turn_sharp_right = "turn_sharp_right"
    turn_slight_left = "turn_slight_left"
    turn_slight_right = "turn_slight_right"
    continue_straight = "continue_straight"
    roundabout_enter = "roundabout_enter"
    roundabout_exit = "roundabout_exit"
    merge = "merge"
    exit_highway = "exit_highway"
    arrive = "arrive"
    depart = "depart"
    u_turn = "u_turn"


@dataclass
class NavWaypoint:
    """Navigation waypoint."""
    lat: float
    lon: float
    type: str  # start, via, destination


@dataclass
class NavRoute:
    """Navigation route."""
    route_id: str
    waypoints: list = field(default_factory=list)
    polyline: str = ""
    total_distance: int = 0
    total_duration: int = 0
    timestamp: float = 0.0


@dataclass
class NavInstruction:
    """Navigation instruction."""
    instruction_type: NavInstructionType
    text: str
    distance: int  # meters
    duration: int  # seconds
    current_road: str
    next_road: str
    distance_remaining: int
    duration_remaining: int
    timestamp: float = 0.0


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate haversine distance between two GPS coordinates.
    
    Returns:
        Distance in meters
    """
    R = 6371000  # Earth radius in meters
    
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = math.sin(delta_phi / 2) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


class NavD:
    """
    Navigation Daemon
    
    Receives navigation data via BLE and publishes cereal messages
    for consumption by other EOP components (MAPD, controlsd).
    """
    
    # Heartbeat timeout (seconds)
    HEARTBEAT_TIMEOUT = 5.0
    
    # Position validation threshold (meters)
    POSITION_THRESHOLD = 50.0
    
    def __init__(self):
        self.params = Params()
        self.enabled = self.params.get_bool("EOPNavEnabled")
        
        # Publishers
        self.pm = messaging.PubMaster(['navInstruction', 'navRoute'])
        
        # Subscribers
        self.sm = messaging.SubMaster(['gpsLocationExternal', 'carState'])
        
        # Navigation state
        self.current_route: Optional[NavRoute] = None
        self.last_instruction: Optional[NavInstruction] = None
        self.heartbeat_time = 0.0
        self.connection_valid = False
        
        # Statistics
        self.messages_received = 0
        self.connection_drops = 0
        
        cloudlog.info("NavD: Initialized")
    
    def process_ble_message(self, message: Dict[str, Any]) -> bool:
        """
        Process incoming BLE navigation message.
        
        Args:
            message: JSON-decoded message from BLE
            
        Returns:
            True if message processed successfully
        """
        try:
            msg_type = message.get('type')
            
            if msg_type == 'route':
                return self._process_route(message)
            elif msg_type == 'instruction':
                return self._process_instruction(message)
            elif msg_type == 'heartbeat':
                return self._process_heartbeat(message)
            else:
                cloudlog.warning(f"NavD: Unknown message type: {msg_type}")
                return False
                
        except Exception as e:
            cloudlog.error(f"NavD: Failed to process BLE message: {e}")
            return False
    
    def _process_route(self, message: Dict[str, Any]) -> bool:
        """Process route message."""
        try:
            waypoints_data = message.get('waypoints', [])
            waypoints = [
                NavWaypoint(
                    lat=wp['lat'],
                    lon=wp['lon'],
                    type=wp.get('type', 'via')
                )
                for wp in waypoints_data
            ]
            
            self.current_route = NavRoute(
                route_id=message.get('route_id', 'unknown'),
                waypoints=waypoints,
                polyline=message.get('polyline', ''),
                total_distance=message.get('total_distance', 0),
                total_duration=message.get('total_duration', 0),
                timestamp=time.monotonic()
            )
            
            self._publish_route()
            self.messages_received += 1
            
            cloudlog.info(f"NavD: Received route {self.current_route.route_id} "
                         f"({len(waypoints)} waypoints, "
                         f"{self.current_route.total_distance}m)")
            return True
            
        except Exception as e:
            cloudlog.error(f"NavD: Failed to process route: {e}")
            return False
    
    def _process_instruction(self, message: Dict[str, Any]) -> bool:
        """Process instruction message."""
        try:
            instruction_data = message.get('instruction', {})
            instruction_type_str = instruction_data.get('type', 'continue_straight')
            
            try:
                instruction_type = NavInstructionType(instruction_type_str)
            except ValueError:
                instruction_type = NavInstructionType.continue_straight
            
            self.last_instruction = NavInstruction(
                instruction_type=instruction_type,
                text=instruction_data.get('text', ''),
                distance=instruction_data.get('distance', 0),
                duration=instruction_data.get('duration', 0),
                current_road=message.get('current_road', ''),
                next_road=message.get('next_road', ''),
                distance_remaining=message.get('progress', {}).get('distance_remaining', 0),
                duration_remaining=message.get('progress', {}).get('duration_remaining', 0),
                timestamp=time.monotonic()
            )
            
            self._publish_instruction()
            self.messages_received += 1
            
            return True
            
        except Exception as e:
            cloudlog.error(f"NavD: Failed to process instruction: {e}")
            return False
    
    def _process_heartbeat(self, message: Dict[str, Any]) -> bool:
        """Process heartbeat message."""
        self.heartbeat_time = time.monotonic()
        self.connection_valid = True
        return True
    
    def _publish_route(self):
        """Publish navRoute cereal message."""
        if self.current_route is None:
            return
        
        dat = messaging.new_message('navRoute')
        dat.valid = True
        
        nav_route = dat.navRoute
        nav_route.routeId = self.current_route.route_id
        nav_route.totalDistance = self.current_route.total_distance
        nav_route.totalDuration = self.current_route.total_duration
        nav_route.polyline = self.current_route.polyline
        
        # Add waypoints
        for wp in self.current_route.waypoints:
            waypoint = nav_route.waypoints.add()
            waypoint.latitude = wp.lat
            waypoint.longitude = wp.lon
            waypoint.type = wp.type
        
        self.pm.send('navRoute', dat)
    
    def _publish_instruction(self):
        """Publish navInstruction cereal message."""
        if self.last_instruction is None:
            return
        
        dat = messaging.new_message('navInstruction')
        dat.valid = True
        
        instruction = dat.navInstruction
        instruction.instructionType = self.last_instruction.instruction_type.value
        instruction.text = self.last_instruction.text
        instruction.distance = self.last_instruction.distance
        instruction.duration = self.last_instruction.duration
        instruction.currentRoad = self.last_instruction.current_road
        instruction.nextRoad = self.last_instruction.next_road
        instruction.distanceRemaining = self.last_instruction.distance_remaining
        instruction.durationRemaining = self.last_instruction.duration_remaining
        
        self.pm.send('navInstruction', dat)
    
    def validate_position(self) -> bool:
        """
        Cross-check phone GPS with vehicle GPS.
        
        Returns:
            True if positions match within threshold
        """
        if self.current_route is None or len(self.current_route.waypoints) == 0:
            return False
        
        # Get vehicle GPS from pigeond
        if not self.sm.updated['gpsLocationExternal']:
            return True  # No new GPS data, assume valid
        
        vehicle_gps = self.sm['gpsLocationExternal']
        
        # Route start should match vehicle position
        route_start = self.current_route.waypoints[0]
        distance = haversine_distance(
            vehicle_gps.latitude, vehicle_gps.longitude,
            route_start.lat, route_start.lon
        )
        
        # Allow threshold deviation (parking lot, etc.)
        return distance < self.POSITION_THRESHOLD
    
    def _handle_connection_lost(self):
        """Handle BLE connection lost."""
        if self.connection_valid:
            cloudlog.warning("NavD: BLE connection lost (heartbeat timeout)")
            self.connection_valid = False
            self.connection_drops += 1
            
            # Clear navigation state
            self.current_route = None
            self.last_instruction = None
    
    def _flag_invalid_navigation(self):
        """Flag navigation as invalid due to position mismatch."""
        cloudlog.warning("NavD: Position mismatch - navigation may be stale")
        # Could publish invalid flag here
    
    def update(self):
        """Single update iteration."""
        if not self.enabled:
            return
        
        # Update subscribers
        self.sm.update(0)
        
        # Check heartbeat timeout
        if time.monotonic() - self.heartbeat_time > self.HEARTBEAT_TIMEOUT:
            self._handle_connection_lost()
        
        # Validate position match (only if we have a route)
        if self.current_route is not None and not self.validate_position():
            self._flag_invalid_navigation()
    
    def run(self):
        """Main daemon loop."""
        cloudlog.info("NavD: Starting daemon")
        
        if not self.enabled:
            cloudlog.info("NavD: Disabled via parameter")
            return
        
        rk = Ratekeeper(1.0)  # 1 Hz update rate
        
        while True:
            self.update()
            rk.keep_time()


def main():
    """Entry point."""
    navd = NavD()
    navd.run()


if __name__ == "__main__":
    main()
