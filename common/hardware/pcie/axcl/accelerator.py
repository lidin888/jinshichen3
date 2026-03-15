"""
AXCL (Axera) PCIe Accelerator HAL Implementation

This module implements the NPU HAL interface for AXCL PCIe accelerators.
Supports AX620 (28 TOPS), AX630 (36 TOPS), and AX650 (64 TOPS).
"""

from __future__ import annotations

import os
import time
import numpy as np
from typing import Any

from openpilot.common.hardware.hal.npu import (
  NPUInterface, NPUCapabilities, NPUCoreType, NPUPrecision,
  ModelConfig, InferenceConfig, ModelHandle, InferenceResult
)


class AXCLAccelerator(NPUInterface):
  """AXCL PCIe accelerator NPU HAL implementation.

  This implementation wraps the AXCL SDK for neural network
  inference on Axera PCIe accelerators.

  AXCL Capabilities:
  - AX620: 28 TOPS INT8
  - AX630: 36 TOPS INT8
  - AX650: 64 TOPS INT8
  - Supports INT8/FP16/BF16
  """

  def __init__(self, hardware=None):
    super().__init__(hardware)
    self._axcl = None
    self._device_id = 0
    self._loaded_models: dict[str, Any] = {}
    self._tops = 28  # Will be updated on init

  def initialize(self) -> None:
    """Initialize AXCL accelerator."""
    try:
      # Try to import AXCL SDK
      import axcl
      self._axcl = axcl

      # Initialize AXCL runtime
      self._axcl.init()

      # Get device info
      dev_info = self._axcl.get_device_info(self._device_id)
      self._tops = self._detect_tops(dev_info)

    except ImportError:
      self._axcl = None
      raise RuntimeError("AXCL SDK not available") from None
    except Exception as e:
      raise RuntimeError(f"Failed to initialize AXCL: {e}") from e

    self._initialized = True

  def _detect_tops(self, dev_info: dict) -> int:
    """Detect TOPS based on device info."""
    # Try to detect from device info
    name = dev_info.get('name', '').lower()

    if 'ax650' in name or '650' in name:
      return 64
    elif 'ax630' in name or '630' in name:
      return 36
    elif 'ax620' in name or '620' in name:
      return 28

    # Default to 28 TOPS
    return 28

  def get_capabilities(self) -> NPUCapabilities:
    """Get NPU hardware capabilities."""
    return NPUCapabilities(
      tops=float(self._tops),
      cores=1,  # AXCL appears as single NPU
      core_types=[NPUCoreType.INT8],
      supported_precisions=[
        NPUPrecision.INT8,
        NPUPrecision.FP16,
        NPUPrecision.BF16
      ],
      max_model_size_mb=1024,  # 1GB max
      supports_quantization=True,
      supports_sparsity=True
    )

  def load_model(self, model_path: str, config: ModelConfig | None = None) -> ModelHandle:
    """Load model from file."""
    if self._axcl is None:
      raise RuntimeError("AXCL not initialized")

    if config is None:
      config = ModelConfig()

    # Check if model file exists
    if not os.path.exists(model_path):
      raise FileNotFoundError(f"Model file not found: {model_path}")

    # Load model using AXCL SDK
    try:
      model = self._axcl.load_model(model_path, device_id=self._device_id)
    except Exception as e:
      raise RuntimeError(f"Failed to load AXCL model: {e}") from e

    # Create model handle
    handle = ModelHandle(model, config)

    # Query input/output shapes
    try:
      input_shapes = self._axcl.get_input_shapes(model)
      output_shapes = self._axcl.get_output_shapes(model)

      handle.set_input_shapes(input_shapes)
      handle.set_output_shapes(output_shapes)
    except Exception:
      pass

    # Store reference
    self._loaded_models[id(handle)] = model

    return handle

  def load_model_from_buffer(self, model_data: bytes, config: ModelConfig | None = None) -> ModelHandle:
    """Load model from memory buffer."""
    if self._axcl is None:
      raise RuntimeError("AXCL not initialized")

    if config is None:
      config = ModelConfig()

    # Load model from buffer
    try:
      model = self._axcl.load_model_from_buffer(model_data, device_id=self._device_id)
    except Exception as e:
      raise RuntimeError(f"Failed to load AXCL model from buffer: {e}") from e

    handle = ModelHandle(model, config)
    self._loaded_models[id(handle)] = model

    return handle

  def unload_model(self, handle: ModelHandle) -> None:
    """Unload model and free resources."""
    if id(handle) in self._loaded_models:
      model = self._loaded_models[id(handle)]
      try:
        self._axcl.unload_model(model)
      except Exception:
        pass
      del self._loaded_models[id(handle)]

  def inference(
    self,
    handle: ModelHandle,
    inputs: dict[str, np.ndarray],
    config: InferenceConfig | None = None
  ) -> InferenceResult:
    """Run synchronous inference."""
    if self._axcl is None:
      raise RuntimeError("AXCL not initialized")

    if id(handle) not in self._loaded_models:
      raise RuntimeError("Model not loaded")

    model = self._loaded_models[id(handle)]

    # Prepare inputs (convert to AXCL format)
    input_list = list(inputs.values())

    # Run inference
    start = time.monotonic()

    try:
      outputs = self._axcl.inference(model, input_list)
    except Exception as e:
      raise RuntimeError(f"AXCL inference failed: {e}") from e

    elapsed_us = int((time.monotonic() - start) * 1e6)

    # Format outputs
    output_dict = {}
    for idx, output in enumerate(outputs):
      output_dict[f"output_{idx}"] = output

    return InferenceResult(
      outputs=output_dict,
      inference_time_us=elapsed_us,
      power_mw=0.0,  # TODO: Get from AXCL
      core_usage=[0]
    )

  def inference_async(
    self,
    handle: ModelHandle,
    inputs: dict[str, np.ndarray],
    callback: callable | None = None
  ) -> Any:
    """Start asynchronous inference."""
    # AXCL supports async via separate API
    if self._axcl is None:
      raise RuntimeError("AXCL not initialized")

    model = self._loaded_models.get(id(handle))
    if model is None:
      raise RuntimeError("Model not loaded")

    input_list = list(inputs.values())

    # Start async inference
    try:
      job_id = self._axcl.inference_async(model, input_list)

      if callback:
        # Store callback for later
        # TODO: Implement callback mechanism
        pass

      return job_id
    except Exception as e:
      raise RuntimeError(f"AXCL async inference failed: {e}") from e

  def wait_async(self, async_handle: Any, timeout_ms: int = 1000) -> InferenceResult:
    """Wait for asynchronous inference to complete."""
    if self._axcl is None:
      raise RuntimeError("AXCL not initialized")

    job_id = async_handle

    # Wait for completion
    start = time.monotonic()
    timeout_sec = timeout_ms / 1000.0

    while (time.monotonic() - start) < timeout_sec:
      try:
        status = self._axcl.get_job_status(job_id)
        if status == 'completed':
          outputs = self._axcl.get_job_result(job_id)

          # Format outputs
          output_dict = {}
          for idx, output in enumerate(outputs):
            output_dict[f"output_{idx}"] = output

          elapsed_us = int((time.monotonic() - start) * 1e6)

          return InferenceResult(
            outputs=output_dict,
            inference_time_us=elapsed_us,
            power_mw=0.0,
            core_usage=[0]
          )
        elif status == 'failed':
          raise RuntimeError("AXCL inference job failed")
      except Exception:
        pass

      time.sleep(0.001)  # 1ms polling

    raise TimeoutError("AXCL inference timeout")

  def get_core_mask(self, cores: list[int]) -> int:
    """Convert core list to AXCL core mask.

    AXCL uses single virtual NPU, so mask is always 1.
    """
    return 1

  def query_memory(self) -> dict[str, int]:
    """Query NPU memory usage."""
    if self._axcl is None:
      return {'total': 0, 'free': 0, 'used': 0}

    try:
      mem_info = self._axcl.get_memory_info(self._device_id)
      return {
        'total': mem_info.get('total', 0),
        'free': mem_info.get('free', 0),
        'used': mem_info.get('used', 0)
      }
    except Exception:
      return {'total': 0, 'free': 0, 'used': 0}

  def set_power_mode(self, mode: str) -> None:
    """Set NPU power mode.

    AXCL doesn't support software power mode switching.
    """

  def shutdown(self) -> None:
    """Shutdown AXCL accelerator."""
    # Unload all models
    for handle_id in list(self._loaded_models.keys()):
      try:
        model = self._loaded_models[handle_id]
        self._axcl.unload_model(model)
      except Exception:
        pass

    self._loaded_models.clear()

    # Deinitialize AXCL
    if self._axcl:
      try:
        self._axcl.deinit()
      except Exception:
        pass

    self._initialized = False
