"""
RK3576 Camera HAL

Hardware abstraction layer for 5-camera system.
Manages camera initialization, streaming, and synchronization.
"""

import time
from typing import Dict, List, Optional
from dataclasses import dataclass

from openpilot.common.hardware.rk3576.config import RK3576Config
from openpilot.common.hardware.rk3576.camera.csi import RK3576CSI


@dataclass
class CameraStream:
    """Camera stream configuration."""
    camera_id: int
    name: str
    width: int
    height: int
    fps: int
    is_streaming: bool = False
    frame_count: int = 0


class RK3576CameraHAL:
    """
    RK3576 Camera Hardware Abstraction Layer
    
    Manages 5-camera array:
    - CSI0: Road camera (primary)
    - CSI1: Wide road camera
    - CSI2: Stereo pair (left/right, synchronized)
    - CSI3: Telephoto camera (long-range)
    """
    
    def __init__(self):
        self.config = RK3576Config()
        self.csi = RK3576CSI()
        self.streams: Dict[str, CameraStream] = {}
        self.initialized = False
        
    def initialize(self):
        """Initialize camera subsystem."""
        # Initialize CSI interfaces
        self.csi.initialize()
        
        # Setup camera streams
        for name, cam_config in self.config.CAMERAS.items():
            self.streams[name] = CameraStream(
                camera_id=cam_config['id'],
                name=name,
                width=cam_config['resolution'][0],
                height=cam_config['resolution'][1],
                fps=cam_config['fps']
            )
        
        self.initialized = True
    
    def start_stream(self, camera_name: str) -> bool:
        """Start streaming from specific camera."""
        if camera_name not in self.streams:
            return False
        
        stream = self.streams[camera_name]
        cam_config = self.config.CAMERAS[camera_name]
        
        # Start CSI stream
        success = self.csi.start_stream(
            camera_id=stream.camera_id,
            width=stream.width,
            height=stream.height,
            fps=stream.fps
        )
        
        if success:
            stream.is_streaming = True
        
        return success
    
    def stop_stream(self, camera_name: str):
        """Stop streaming from specific camera."""
        if camera_name not in self.streams:
            return
        
        stream = self.streams[camera_name]
        self.csi.stop_stream(stream.camera_id)
        stream.is_streaming = False
    
    def start_all_streams(self):
        """Start streaming from all cameras."""
        for name in self.config.CAMERAS.keys():
            self.start_stream(name)
    
    def stop_all_streams(self):
        """Stop all camera streams."""
        for name in self.streams.keys():
            self.stop_stream(name)
    
    def get_frame(self, camera_name: str, timeout_ms: int = 100) -> Optional[bytes]:
        """Get frame from camera."""
        if camera_name not in self.streams:
            return None
        
        stream = self.streams[camera_name]
        if not stream.is_streaming:
            return None
        
        frame = self.csi.get_frame(stream.camera_id, timeout_ms)
        if frame:
            stream.frame_count += 1
        
        return frame
    
    def get_fps_stats(self) -> Dict[str, float]:
        """Get actual FPS for each camera."""
        return {
            name: self.csi.get_actual_fps(stream.camera_id)
            for name, stream in self.streams.items()
            if stream.is_streaming
        }
    
    def sync_stereo_cameras(self) -> bool:
        """Synchronize stereo camera pair (left/right)."""
        # RK3576 supports hardware sync for stereo
        return self.csi.enable_hardware_sync(
            master_id=2,  # stereo_left
            slave_id=3    # stereo_right
        )
    
    def get_camera_info(self, camera_name: str) -> Optional[dict]:
        """Get camera information."""
        if camera_name not in self.config.CAMERAS:
            return None
        
        cam_config = self.config.CAMERAS[camera_name]
        stream = self.streams.get(camera_name)
        
        return {
            'name': camera_name,
            'id': cam_config['id'],
            'sensor': cam_config['sensor'],
            'focal_length': cam_config['focal_length'],
            'fov': cam_config['fov'],
            'resolution': cam_config['resolution'],
            'fps': cam_config['fps'],
            'is_streaming': stream.is_streaming if stream else False,
            'frame_count': stream.frame_count if stream else 0,
        }
    
    def cleanup(self):
        """Cleanup camera resources."""
        self.stop_all_streams()
        self.csi.cleanup()
        self.initialized = False
