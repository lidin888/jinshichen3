"""
NPU (Neural Processing Unit) Hardware Abstraction Layer (HAL)

This module provides a platform-agnostic interface for NPU inference operations.
Abstracts RKNN, QNN, TensorRT, and other inference engines.

Example Usage:
    from openpilot.system.hardware import HARDWARE

    npu = HARDWARE.get_npu_hal()

    # Load model
    model = npu.load_model('/path/to/model.rknn', core_mask=[0, 1, 2])

    # Prepare inputs
    inputs = {'input': camera_frame}

    # Run inference
    outputs = npu.inference(model, inputs)

    # Process results
    detections = outputs['output']
"""

from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from typing import Any
import numpy as np

from openpilot.common.hardware.hal.base import HALInterface


class NPUCoreType(Enum):
  """NPU core types."""
  INT8 = auto()        # Integer 8-bit optimized core
  FP16 = auto()        # Floating point 16-bit optimized core
  FP32 = auto()        # Floating point 32-bit optimized core
  VERSATILE = auto()   # General purpose core


class NPUPrecision(Enum):
  """Supported inference precisions."""
  INT8 = auto()
  FP16 = auto()
  FP32 = auto()
  BF16 = auto()
  INT4 = auto()


@dataclass
class NPUCapabilities:
  """NPU hardware capabilities.

  Attributes:
    tops: Peak performance in TOPS
    cores: Total number of NPU cores
    core_types: List of core types available
    supported_precisions: Supported data type precisions
    max_model_size_mb: Maximum model size in MB
    supports_quantization: Supports INT8/INT4 quantization
    supports_sparsity: Supports sparse matrix operations
  """
  tops: float
  cores: int
  core_types: list[NPUCoreType]
  supported_precisions: list[NPUPrecision]
  max_model_size_mb: int
  supports_quantization: bool
  supports_sparsity: bool

  def supports_precision(self, precision: NPUPrecision) -> bool:
    """Check if precision is supported."""
    return precision in self.supported_precisions


@dataclass
class ModelConfig:
  """Model loading configuration.

  Attributes:
    core_mask: Which cores to use (None=all, [0,1]=specific)
    priority: Inference priority (0=low, 99=high)
    async_mode: Enable asynchronous inference
    precision: Target precision (None=auto)
    optimization_level: Optimization aggressiveness (0-3)
  """
  core_mask: list[int] | None = None
  priority: int = 50
  async_mode: bool = False
  precision: NPUPrecision | None = None
  optimization_level: int = 2


@dataclass
class InferenceConfig:
  """Inference execution configuration.

  Attributes:
    timeout_ms: Maximum inference time
    copy_outputs: Copy outputs from NPU memory
    wait_for_completion: Block until inference done
  """
  timeout_ms: int = 1000
  copy_outputs: bool = True
  wait_for_completion: bool = True


class ModelHandle:
  """Opaque handle to loaded model.

  This class wraps platform-specific model handles and provides
  a unified interface for model operations.

  Note:
    Do not create directly. Use NPUInterface.load_model().
  """

  def __init__(self, platform_handle: Any, config: ModelConfig) -> None:
    self._handle = platform_handle
    self._config = config
    self._input_shapes: dict[str, tuple] = {}
    self._output_shapes: dict[str, tuple] = {}

  @property
  def platform_handle(self) -> Any:
    """Get underlying platform-specific handle."""
    return self._handle

  @property
  def config(self) -> ModelConfig:
    """Get model configuration."""
    return self._config

  def set_input_shapes(self, shapes: dict[str, tuple]) -> None:
    """Set expected input tensor shapes."""
    self._input_shapes = shapes

  def set_output_shapes(self, shapes: dict[str, tuple]) -> None:
    """Set expected output tensor shapes."""
    self._output_shapes = shapes

  def get_input_shapes(self) -> dict[str, tuple]:
    """Get input tensor shapes."""
    return self._input_shapes

  def get_output_shapes(self) -> dict[str, tuple]:
    """Get output tensor shapes."""
    return self._output_shapes


@dataclass
class InferenceResult:
  """NPU inference result.

  Attributes:
    outputs: Dictionary of output tensors
    inference_time_us: Inference time in microseconds
    power_mw: Estimated power consumption in mW
    core_usage: List of cores used
  """
  outputs: dict[str, np.ndarray]
  inference_time_us: int
  power_mw: float
  core_usage: list[int]


class NPUInterface(HALInterface):
  """Hardware-agnostic NPU inference interface.

  This abstract class defines the contract for neural network
  inference across all platforms. Supports both synchronous and
  asynchronous inference modes.

  Thread Safety:
    Model loading is typically not thread-safe. Inference may be
    thread-safe depending on platform. Check capabilities.

  Memory Management:
    Loaded models consume NPU memory. Call unload_model() when done.
  """

  @abstractmethod
  def get_capabilities(self) -> NPUCapabilities:
    """Get NPU hardware capabilities.

    Returns:
      NPUCapabilities describing hardware features
    """

  @abstractmethod
  def load_model(self, model_path: str, config: ModelConfig | None = None) -> ModelHandle:
    """Load model from file.

    Args:
      model_path: Path to model file (.rknn, .onnx, etc.)
      config: Model configuration

    Returns:
      Model handle for inference

    Raises:
      FileNotFoundError: If model file doesn't exist
      RuntimeError: If model can't be loaded (invalid format, etc.)
      MemoryError: If NPU memory exhausted
    """

  @abstractmethod
  def load_model_from_buffer(self, model_data: bytes, config: ModelConfig | None = None) -> ModelHandle:
    """Load model from memory buffer.

    Args:
      model_data: Model file contents as bytes
      config: Model configuration

    Returns:
      Model handle for inference
    """

  @abstractmethod
  def unload_model(self, handle: ModelHandle) -> None:
    """Unload model and free resources.

    Args:
      handle: Model handle from load_model()
    """

  @abstractmethod
  def inference(
    self,
    handle: ModelHandle,
    inputs: dict[str, np.ndarray],
    config: InferenceConfig | None = None
  ) -> InferenceResult:
    """Run synchronous inference.

    Args:
      handle: Model handle
      inputs: Dictionary of input tensors
      config: Inference configuration

    Returns:
      InferenceResult with outputs and metadata

    Raises:
      RuntimeError: If inference fails
      TimeoutError: If inference exceeds timeout
    """

  @abstractmethod
  def inference_async(
    self,
    handle: ModelHandle,
    inputs: dict[str, np.ndarray],
    callback: callable | None = None
  ) -> Any:
    """Start asynchronous inference.

    Args:
      handle: Model handle
      inputs: Input tensors
      callback: Function to call when inference completes

    Returns:
      Async job handle (platform-specific)
    """

  @abstractmethod
  def wait_async(self, async_handle: Any, timeout_ms: int = 1000) -> InferenceResult:
    """Wait for asynchronous inference to complete.

    Args:
      async_handle: Handle from inference_async()
      timeout_ms: Maximum wait time

    Returns:
      InferenceResult
    """

  @abstractmethod
  def get_core_mask(self, cores: list[int]) -> int:
    """Convert core list to platform-specific mask.

    Args:
      cores: List of core indices (e.g., [0, 1, 2])

    Returns:
      Platform-specific core mask
    """

  @abstractmethod
  def query_memory(self) -> dict[str, int]:
    """Query NPU memory usage.

    Returns:
      Dictionary with 'total', 'free', 'used' in bytes
    """

  @abstractmethod
  def set_power_mode(self, mode: str) -> None:
    """Set NPU power mode.

    Args:
      mode: 'performance', 'balanced', or 'efficiency'
    """

  def initialize(self) -> None:
    """Initialize NPU subsystem."""
    self._initialized = True

  def shutdown(self) -> None:
    """Shutdown NPU subsystem."""
    self._initialized = False


__all__ = [
  # Enums
  'NPUCoreType',
  'NPUPrecision',

  # Dataclasses
  'NPUCapabilities',
  'ModelConfig',
  'InferenceConfig',
  'InferenceResult',

  # Classes
  'ModelHandle',
  'NPUInterface',
]
