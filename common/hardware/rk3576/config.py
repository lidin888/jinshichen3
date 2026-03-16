"""
RK3576 Configuration

Platform-specific configuration for RK3576 Premium tier.
Based on SDK: rp-rk3576/pro-rk3576x from RongPin
"""

from dataclasses import dataclass
from typing import List, Tuple, Optional


@dataclass
class RK3576Config:
    """
    RK3576 Premium Platform Configuration
    
    Hardware Specs:
    - CPU: Quad-core Cortex-A72 + Quad-core Cortex-A53 (same as RK3588)
    - NPU: 6 TOPS across 3 cores (same as RK3588)
    - GPU: Mali-G52 (vs Mali-G610 on RK3588)
    - Cameras: 5x OX03C10 (8mm + 16mm telephoto)
    - Display: 9.3-inch 1600x600 DSI
    - Stereo: 160mm baseline (vs 80mm on RK3588)
    """
    
    # Platform identification
    PLATFORM_NAME = "rk3576"
    PLATFORM_TIER = "premium"  # premium vs base (rk3588)
    
    # CPU Configuration (same as RK3588)
    BIG_CORES = [0, 1, 2, 3]  # A72 cores
    LITTLE_CORES = [4, 5, 6, 7]  # A53 cores
    
    # NPU Configuration (same as RK3588)
    NPU_CORES = 3
    NPU_TOPS = 6.0
    NPU_CORE_FREQ_MHZ = 1000
    
    # Camera Configuration (5 cameras vs 4 on RK3588)
    # Lens focal lengths: wide=1.7mm, road=8mm, tele=16mm, stereo L/R=3.6mm
    # Sensors: Road/Wide/Tele = OX03C10, Stereo L/R = GC4653 (same as RK3588)
    CAMERAS = {
        'road': {
            'id': 0,
            'sensor': 'OX03C10',
            'focal_length': '8mm',
            'fov': '120°',
            'resolution': (1920, 1280),
            'fps': 30,
            'purpose': 'primary_driving',
            'npu_core': 0,
        },
        'wide_road': {
            'id': 1,
            'sensor': 'OX03C10',
            'focal_length': '1.7mm',  # Ultra-wide for context
            'fov': '150°',
            'resolution': (1920, 1280),
            'fps': 30,
            'purpose': 'wide_context',
            'npu_core': 0,
        },
        'stereo_left': {
            'id': 2,
            'sensor': 'GC4653',  # Same as RK3588 - GC4653 for stereo
            'focal_length': '3.6mm',
            'fov': '110°',
            'resolution': (2560, 1440),  # GC4653 native resolution
            'fps': 30,
            'purpose': 'stereo_depth_left',
            'npu_core': 1,
        },
        'stereo_right': {
            'id': 3,
            'sensor': 'GC4653',  # Same as RK3588 - GC4653 for stereo
            'focal_length': '3.6mm',
            'fov': '110°',
            'resolution': (2560, 1440),  # GC4653 native resolution
            'fps': 30,
            'purpose': 'stereo_depth_right',
            'npu_core': 1,
        },
        'telephoto': {
            'id': 4,
            'sensor': 'OX03C10',
            'focal_length': '16mm',  # Telephoto for long-range
            'fov': '20°',
            'resolution': (1920, 1280),
            'fps': 30,
            'purpose': 'long_range_detection',  # 150-300m
            'npu_core': 2,
        },
    }
    
    # Stereo Configuration
    # RK3576: 160mm baseline (premium)
    # RK3588: 80mm baseline (standard)
    STEREO_BASELINE_MM = 160  # 2x RK3588 (80mm) for 2x depth range (160m vs 80m)
    STEREO_MAX_DEPTH_M = 160  # 2x RK3588's 80m (proportional to 160mm baseline)
    STEREO_MIN_DEPTH_M = 0.5
    
    # Display Configuration
    # RK3576: 9.3-inch 1600x600 (premium ultrawide)
    # RK3588: 7-inch 1024x600 (standard)
    DISPLAY = {
        'primary': {
            'type': 'DSI',
            'resolution': (1600, 600),  # Ultrawide 21:9 aspect ratio
            'diagonal_inch': 9.3,
            'touch': True,
        },
        'secondary': {
            'type': 'HDMI',  # Debug/mirror display
            'resolution': (1920, 1080),
            'optional': True,
        }
    }
    
    # NPU Model Allocation (similar to RK3588 but with telephoto)
    NPU_ALLOCATION = {
        'core_0': {
            'models': ['driving_vision', 'long_range_vision'],  # + telephoto
            'camera': ['road', 'telephoto'],
            'tops_budget': 2.0,
        },
        'core_1': {
            'models': ['SceneSeg', 'PP-LiteSeg'],
            'camera': ['stereo_left'],
            'tops_budget': 1.5,
        },
        'core_2': {
            'models': ['Policy', 'YOLO-road', 'YOLO-stereo_right'],
            'camera': ['road', 'stereo_right'],
            'tops_budget': 1.3,
        }
    }
    
    # Dual-Model Architecture (unique to RK3576)
    DUAL_MODEL_MODE = True  # Enable standard + long-range models
    LONG_RANGE_MODEL_DISTANCE_M = 150  # Switch to long-range at 150m
    
    # Memory Configuration
    DMA_BUF_HEAPS = ['system', 'cma', 'uncached']
    ZERO_COPY_ENABLED = True
    
    # Performance Policy
    THERMAL_THROTTLE_TEMP_C = 80
    THERMAL_SHUTDOWN_TEMP_C = 95
    
    # Pin Configuration (board-specific)
    GPIO_PINS = {
        'fan_pwm': 'GPIO4_A7',
        'fan_tach': 'GPIO4_A6',
        'led_power': 'GPIO3_C7',
        'led_status': 'GPIO3_C6',
        'can0_stb': 'GPIO2_B0',
        'can1_stb': 'GPIO2_B1',
    }
    
    # CSI Interface Configuration (5 cameras)
    CSI_INTERFACES = {
        'csi0': {'lanes': 4, 'cameras': ['road']},
        'csi1': {'lanes': 4, 'cameras': ['wide_road']},
        'csi2': {'lanes': 4, 'cameras': ['stereo_left', 'stereo_right']},  # Dual
        'csi3': {'lanes': 4, 'cameras': ['telephoto']},  # Dedicated to telephoto
    }
    
    @classmethod
    def get_camera_config(cls, camera_name: str) -> Optional[dict]:
        """Get configuration for specific camera."""
        return cls.CAMERAS.get(camera_name)
    
    @classmethod
    def get_npu_core_for_camera(cls, camera_name: str) -> int:
        """Get assigned NPU core for camera."""
        cam = cls.CAMERAS.get(camera_name)
        return cam['npu_core'] if cam else 0
    
    @classmethod
    def is_telephoto_enabled(cls) -> bool:
        """Check if telephoto camera is configured."""
        return 'telephoto' in cls.CAMERAS
    
    @classmethod
    def get_stereo_baseline_m(cls) -> float:
        """Get stereo baseline in meters."""
        return cls.STEREO_BASELINE_MM / 1000.0
