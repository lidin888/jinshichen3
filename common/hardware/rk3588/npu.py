"""RK3588 NPU HAL Implementation — Direct RKNN wrapper following lubancat pattern.

This module IS the HAL implementation - no wrapper layer.
RKNNRuntime inherits from NPUInterface for cross-platform compatibility.

Usage (HAL style):
  from openpilot.system.hardware import HARDWARE
  npu = HARDWARE.get_npu_hal()
  model = npu.load_model('/path/to/model.rknn')
  result = npu.inference(model, {'input': frame})

Usage (Legacy style - still works):
  from openpilot.common.hardware.rk3588.npu import RKNNRuntime
  runtime = RKNNRuntime("/path/to/model.rknn", cores="0,1")
  outputs = runtime.infer(image)

Reference:
  ~/lubancat/lubancat_ai_manual_code/dev_env/rknn_toolkit_lite2/examples/
"""

from __future__ import annotations

import time
from typing import Any
import numpy as np

from openpilot.common.hardware.hal.npu import (
  NPUInterface, NPUCapabilities, NPUCoreType, NPUPrecision,
  ModelConfig, InferenceConfig, ModelHandle, InferenceResult
)

# Import RKNNLite (conditionally for testing on non-RK3588 platforms)
try:
  from rknnlite.api import RKNNLite
  RKNN_AVAILABLE = True
except ImportError:
  RKNN_AVAILABLE = False
  RKNNLite = None


# ============================================================================
# Core Mask Mapping
# ============================================================================

CORE_MASK_MAP = {
  "0": 1, "1": 2, "2": 4,           # Single cores
  "0,1": 3, "0,2": 5, "1,2": 6,     # Dual cores
  "0,1,2": 7, "all": 7,             # Triple cores / all
}


def parse_core_mask(cores: str | None) -> int:
  """Convert core string to RKNNLite core mask integer."""
  if cores is None or cores == "all":
    return 7
  return CORE_MASK_MAP.get(cores.strip().lower(), 7)


# ============================================================================
# RK3588 NPU HAL Implementation
# ============================================================================

class RKNNRuntime(NPUInterface):
  """RK3588 NPU HAL - Direct RKNN implementation following lubancat pattern.

  This class IS the HAL implementation - no wrapper layer.
  Inherits from NPUInterface for cross-platform compatibility.
  """

  # RK3588 NPU specs
  CAPABILITIES = NPUCapabilities(
    tops=6.0,
    cores=3,
    core_types=[NPUCoreType.INT8, NPUCoreType.FP16],
    supported_precisions=[NPUPrecision.INT8, NPUPrecision.FP16],
    max_model_size_mb=512,
    supports_quantization=True,
    supports_sparsity=False,
  )

  def __init__(self, model_path: str | None = None, cores: str | None = "all", hardware=None):
    """Initialize RKNN NPU HAL.

    Args:
      model_path: Path to .rknn model file (optional, for legacy direct use)
      cores: NPU cores to use ("0", "1", "2", "0,1", "0,1,2", "all")
      hardware: RK3588Hardware instance (optional, for HAL compatibility)
    """
    super().__init__(hardware)

    self._models: dict[int, Any] = {}  # handle_id -> RKNNLite
    self._model_counter = 0
    self._power_mode = 'balanced'

    # For legacy direct usage
    if model_path is not None:
      if not RKNN_AVAILABLE:
        raise RuntimeError("RKNNLite not available")

      self.rknn = RKNNLite()
      ret = self.rknn.load_rknn(str(model_path))
      if ret != 0:
        raise RuntimeError(f"load_rknn failed: {ret}")

      core_mask = parse_core_mask(cores)
      ret = self.rknn.init_runtime(core_mask=core_mask)
      if ret != 0:
        raise RuntimeError(f"init_runtime failed: {ret}")
    else:
      self.rknn = None

  # ========================================================================
  # HAL Interface Methods
  # ========================================================================

  def initialize(self) -> None:
    """Initialize NPU subsystem (HAL requirement)."""
    if not RKNN_AVAILABLE:
      raise RuntimeError("RKNNLite not available - install rknn-toolkit-lite2")
    self._initialized = True

  def shutdown(self) -> None:
    """Shutdown NPU subsystem (HAL requirement)."""
    for runtime in list(self._models.values()):
      runtime.release()
    self._models.clear()
    if self.rknn is not None:
      self.rknn.release()
      self.rknn = None
    self._initialized = False

  def get_capabilities(self) -> NPUCapabilities:
    """Get NPU hardware capabilities (HAL method)."""
    return self.CAPABILITIES

  def load_model(self, model_path: str, config: ModelConfig | None = None) -> ModelHandle:
    """Load model from file (HAL method)."""
    self._ensure_initialized()

    if config is None:
      config = ModelConfig()

    cores_str = "all"
    if config.core_mask is not None:
      cores_str = ",".join(str(c) for c in config.core_mask)

    # Create RKNN runtime
    rknn = RKNNLite()
    ret = rknn.load_rknn(str(model_path))
    if ret != 0:
      raise RuntimeError(f"load_rknn failed: {ret}")

    core_mask = parse_core_mask(cores_str)
    ret = rknn.init_runtime(core_mask=core_mask)
    if ret != 0:
      raise RuntimeError(f"init_runtime failed: {ret}")

    # Store and create handle
    self._model_counter += 1
    handle_id = self._model_counter
    self._models[handle_id] = rknn

    handle = ModelHandle(handle_id, config)
    return handle

  def load_model_from_buffer(self, model_data: bytes, config: ModelConfig | None = None) -> ModelHandle:
    """Load model from memory buffer (HAL method)."""
    import tempfile

    with tempfile.NamedTemporaryFile(suffix='.rknn', delete=False) as f:
      f.write(model_data)
      temp_path = f.name

    return self.load_model(temp_path, config)

  def unload_model(self, handle: ModelHandle) -> None:
    """Unload model and free resources (HAL method)."""
    handle_id = handle.platform_handle

    if handle_id in self._models:
      self._models[handle_id].release()
      del self._models[handle_id]

  def inference(self, handle: ModelHandle, inputs: dict[str, np.ndarray],
                config: InferenceConfig | None = None) -> InferenceResult:
    """Run synchronous inference (HAL method)."""
    if config is None:
      config = InferenceConfig()

    handle_id = handle.platform_handle
    if handle_id not in self._models:
      # Legacy: use self.rknn
      if self.rknn is None:
        raise RuntimeError("No model loaded")
      rknn = self.rknn
    else:
      rknn = self._models[handle_id]

    input_arrays = list(inputs.values())
    if len(input_arrays) == 1:
      input_data = input_arrays[0]
    else:
      input_data = input_arrays

    start_time = time.monotonic()
    outputs = rknn.inference(inputs=[input_data])
    inference_time_us = int((time.monotonic() - start_time) * 1e6)

    if outputs is None:
      raise RuntimeError("RKNN inference failed")

    output_dict = {f'output_{i}': output for i, output in enumerate(outputs)}

    return InferenceResult(
      outputs=output_dict,
      inference_time_us=inference_time_us,
      power_mw=0.0,
      core_usage=handle.config.core_mask or [0, 1, 2]
    )

  def inference_async(self, handle: ModelHandle, inputs: dict[str, np.ndarray],
                     callback: callable | None = None) -> Any:
    """Start asynchronous inference (HAL method)."""
    result = self.inference(handle, inputs)
    if callback is not None:
      callback(result)
    return handle.platform_handle

  def wait_async(self, async_handle: Any, timeout_ms: int = 1000) -> InferenceResult:
    """Wait for asynchronous inference to complete (HAL method)."""
    return InferenceResult(outputs={}, inference_time_us=0, power_mw=0.0, core_usage=[])

  def get_core_mask(self, cores: list[int]) -> int:
    """Convert core list to RKNN core mask (HAL method)."""
    cores_str = ",".join(str(c) for c in cores)
    return parse_core_mask(cores_str)

  def query_memory(self) -> dict[str, int]:
    """Query NPU memory usage (HAL method)."""
    return {
      'total': 512 * 1024 * 1024,
      'free': 256 * 1024 * 1024,
      'used': 256 * 1024 * 1024,
    }

  def set_power_mode(self, mode: str) -> None:
    """Set NPU power mode (HAL method)."""
    self._power_mode = mode

  # ========================================================================
  # LubanCat-Style Direct Methods (Legacy + Preferred)
  # ========================================================================

  def infer(self, inputs: np.ndarray | list[np.ndarray]) -> list[np.ndarray]:
    """Run inference on RKNN NPU (LubanCat pattern).

    Args:
      inputs: Input array(s)

    Returns:
      List of output arrays
    """
    if isinstance(inputs, np.ndarray):
      inputs = [inputs]

    outputs = self.rknn.inference(inputs=inputs)
    if outputs is None:
      raise RuntimeError("RKNN inference failed")

    return outputs

  def release(self) -> None:
    """Release RKNN resources (LubanCat pattern)."""
    if self.rknn is not None:
      self.rknn.release()
      self.rknn = None

  def __del__(self):
    """Destructor - ensure resources are released."""
    self.release()

  def __enter__(self):
    """Context manager entry."""
    return self

  def __exit__(self, exc_type, exc_val, exc_tb):
    """Context manager exit."""
    self.release()

  # ========================================================================
  # Internal Helpers
  # ========================================================================

  def _ensure_initialized(self) -> None:
    """Ensure NPU is initialized."""
    if not self._initialized:
      self.initialize()


# ============================================================================
# Backward Compatibility Alias
# ============================================================================

RK3588NPU = RKNNRuntime

__all__ = ['RKNNRuntime', 'RK3588NPU', 'parse_core_mask', 'RKNN_AVAILABLE']
