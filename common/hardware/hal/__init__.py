"""
Hardware Abstraction Layer (HAL) Package

This package provides platform-agnostic interfaces for hardware operations.
All platform-specific code is abstracted behind these interfaces.

Usage:
    from openpilot.common.hardware.hal import (
        GPIOInterface, CameraHAL, NPUInterface,
        GPSInterface, AcceleratorInterface
    )
    from openpilot.system.hardware import HARDWARE

    # Get HAL instances through hardware singleton
    gpio = HARDWARE.get_gpio_hal()
    camera = HARDWARE.get_camera_hal()
    npu = HARDWARE.get_npu_hal()

Architecture:
    Application Code
          |
          v
    common.hardware.hal (this package) - Platform-agnostic interfaces
          |
          v
    common.hardware.{platform} - Platform implementations
          |
          v
    Hardware Drivers

Supported Platforms:
    - RK3588 (Rockchip) - Base tier (4 cameras)
    - RK3576 (Rockchip) - Premium tier (5 cameras + telephoto)
"""

from openpilot.common.hardware.hal.base import (
  HardwareCapability,
  PlatformInfo,
  ResourceLimits,
  HALInterface,
  HALProvider,
  HardwareCapabilities,
  HAL_GPIO,
  HAL_CAMERA,
  HAL_NPU,
  HAL_GPS,
  HAL_ACCELERATOR,
)

from openpilot.common.hardware.hal.gpio import (
  GPIOEdge,
  GPIODirection,
  GPIOPull,
  GPIOConfig,
  InterruptEvent,
  InterruptCallback,
  GPIOInterface,
  PinMapping,
)

from openpilot.common.hardware.hal.camera import (
  PixelFormat,
  CameraType,
  CameraConfig,
  Frame,
  CameraInfo,
  CameraHAL,
)

from openpilot.common.hardware.hal.npu import (
  NPUCoreType,
  NPUPrecision,
  NPUCapabilities,
  ModelConfig,
  InferenceConfig,
  ModelHandle,
  InferenceResult,
  NPUInterface,
)

from openpilot.common.hardware.hal.gps import (
  GPSFixType,
  GPSSystem,
  GPSConfig,
  GPSData,
  GPSTime,
  GPSInfo,
  GPSInterface,
)

from openpilot.common.hardware.hal.accelerator import (
  AcceleratorType,
  InterpolationType,
  RotationAngle,
  AcceleratorCapabilities,
  ResizeConfig,
  CropConfig,
  TransformResult,
  AcceleratorInterface,
)

from openpilot.common.hardware.hal.storage import (
  StorageInterface,
)

__all__ = [
  # Base classes
  'HardwareCapability',
  'PlatformInfo',
  'ResourceLimits',
  'HALInterface',
  'HALProvider',
  'HardwareCapabilities',

  # Type aliases
  'HAL_GPIO',
  'HAL_CAMERA',
  'HAL_NPU',
  'HAL_GPS',
  'HAL_ACCELERATOR',

  # GPIO
  'GPIOEdge',
  'GPIODirection',
  'GPIOPull',
  'GPIOConfig',
  'InterruptEvent',
  'InterruptCallback',
  'GPIOInterface',
  'PinMapping',

  # Camera
  'PixelFormat',
  'CameraType',
  'CameraConfig',
  'Frame',
  'CameraInfo',
  'CameraHAL',

  # NPU
  'NPUCoreType',
  'NPUPrecision',
  'NPUCapabilities',
  'ModelConfig',
  'InferenceConfig',
  'ModelHandle',
  'InferenceResult',
  'NPUInterface',

  # GPS
  'GPSFixType',
  'GPSSystem',
  'GPSConfig',
  'GPSData',
  'GPSTime',
  'GPSInfo',
  'GPSInterface',

  # Accelerator
  'AcceleratorType',
  'InterpolationType',
  'RotationAngle',
  'AcceleratorCapabilities',
  'ResizeConfig',
  'CropConfig',
  'TransformResult',
  'AcceleratorInterface',

  # Storage
  'StorageInterface',
]

__version__ = "1.1.0"
