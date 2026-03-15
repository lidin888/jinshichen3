"""
Hailo PCIe Accelerator HAL Implementation

This module implements the NPU HAL interface for Hailo-8 PCIe accelerators.
Supports Hailo-8 (26 TOPS INT8).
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


class HailoAccelerator(NPUInterface):
  """Hailo-8 PCIe accelerator NPU HAL implementation.

  This implementation wraps the Hailo SDK for neural network
  inference on Hailo-8 PCIe accelerators.

  Hailo-8 Capabilities:
  - 26 TOPS INT8
  - Supports INT8/FP16
  - Built-in preprocessing (resize, crop, format conversion)
  """

  def __init__(self, hardware=None):
    super().__init__(hardware)
    self._hailo = None
    self._device = None
    self._loaded_models: dict[str, Any] = {}

  def initialize(self) -> None:
    """Initialize Hailo accelerator."""
    try:
      # Try to import Hailo SDK
      from hailo_platform import Device, HEF, InferVStreams
      self._hailo = {
        'Device': Device,
        'HEF': HEF,
        'InferVStreams': InferVStreams
      }

      # Open Hailo device
      self._device = Device()

    except ImportError:
      self._hailo = None
      raise RuntimeError("Hailo SDK not available")
    except Exception as e:
      raise RuntimeError(f"Failed to initialize Hailo: {e}")

    self._initialized = True

  def get_capabilities(self) -> NPUCapabilities:
    """Get NPU hardware capabilities."""
    return NPUCapabilities(
      tops=26.0,
      cores=1,  # Hailo-8 appears as single NPU
      core_types=[NPUCoreType.INT8],
      supported_precisions=[
        NPUPrecision.INT8,
        NPUPrecision.FP16
      ],
      max_model_size_mb=512,  # 512MB max for Hailo-8
      supports_quantization=True,
      supports_sparsity=True
    )

  def load_model(self, model_path: str, config: ModelConfig | None = None) -> ModelHandle:
    """Load model from file."""
    if self._hailo is None or self._device is None:
      raise RuntimeError("Hailo not initialized")

    if config is None:
      config = ModelConfig()

    # Check if model file exists
    if not os.path.exists(model_path):
      raise FileNotFoundError(f"Model file not found: {model_path}")

    # Load HEF (Hailo Executable Format)
    try:
      hef = self._hailo['HEF'](model_path)

      # Configure network groups
      configure_params = self._device.create_configure_params(hef)
      network_group = self._device.configure(hef, configure_params)

      # Get virtual streams params
      input_vstreams_params = network_group.get_input_vstream_info()
      output_vstreams_params = network_group.get_output_vstream_info()

      model = {
        'hef': hef,
        'network_group': network_group,
        'input_params': input_vstreams_params,
        'output_params': output_vstreams_params
      }

    except Exception as e:
      raise RuntimeError(f"Failed to load Hailo model: {e}")

    # Create model handle
    handle = ModelHandle(model, config)

    # Query input/output shapes
    try:
      input_shapes = {}
      for idx, param in enumerate(input_vstreams_params):
        input_shapes[f"input_{idx}"] = tuple(param.shape)

      output_shapes = {}
      for idx, param in enumerate(output_vstreams_params):
        output_shapes[f"output_{idx}"] = tuple(param.shape)

      handle.set_input_shapes(input_shapes)
      handle.set_output_shapes(output_shapes)
    except Exception:
      pass

    # Store reference
    self._loaded_models[id(handle)] = model

    return handle

  def load_model_from_buffer(self, model_data: bytes, config: ModelConfig | None = None) -> ModelHandle:
    """Load model from memory buffer."""
    # Hailo requires HEF files, write to temp file first
    import tempfile

    with tempfile.NamedTemporaryFile(suffix='.hef', delete=False) as f:
      f.write(model_data)
      temp_path = f.name

    try:
      handle = self.load_model(temp_path, config)
      return handle
    finally:
      try:
        os.unlink(temp_path)
      except Exception:
        pass

  def unload_model(self, handle: ModelHandle) -> None:
    """Unload model and free resources."""
    if id(handle) in self._loaded_models:
      model = self._loaded_models[id(handle)]
      try:
        # Release network group
        if 'network_group' in model:
          model['network_group'].release()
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
    if self._hailo is None or self._device is None:
      raise RuntimeError("Hailo not initialized")

    if id(handle) not in self._loaded_models:
      raise RuntimeError("Model not loaded")

    model = self._loaded_models[id(handle)]
    network_group = model['network_group']

    # Prepare inputs
    input_list = list(inputs.values())

    # Run inference with virtual streams
    start = time.monotonic()

    try:
      with self._hailo['InferVStreams'](network_group) as vstreams:
        # Write inputs
        for idx, data in enumerate(input_list):
          vstreams.input().write(data)

        # Read outputs
        outputs = []
        for _ in range(len(model['output_params'])):
          output = vstreams.output().read()
          outputs.append(output)

    except Exception as e:
      raise RuntimeError(f"Hailo inference failed: {e}")

    elapsed_us = int((time.monotonic() - start) * 1e6)

    # Format outputs
    output_dict = {}
    for idx, output in enumerate(outputs):
      output_dict[f"output_{idx}"] = output

    return InferenceResult(
      outputs=output_dict,
      inference_time_us=elapsed_us,
      power_mw=0.0,  # TODO: Get from Hailo
      core_usage=[0]
    )

  def inference_async(
    self,
    handle: ModelHandle,
    inputs: dict[str, np.ndarray],
    callback: callable | None = None
  ) -> Any:
    """Start asynchronous inference.

    Note: Hailo SDK supports async, but this is a simplified implementation.
    """
    # For now, run sync and call callback
    result = self.inference(handle, inputs)

    if callback:
      callback(result)

    return result

  def wait_async(self, async_handle: Any, timeout_ms: int = 1000) -> InferenceResult:
    """Wait for asynchronous inference to complete."""
    # Async is sync in our implementation
    return async_handle

  def get_core_mask(self, cores: list[int]) -> int:
    """Convert core list to Hailo core mask.

    Hailo-8 uses single core, so mask is always 1.
    """
    return 1

  def query_memory(self) -> dict[str, int]:
    """Query NPU memory usage."""
    if self._device is None:
      return {'total': 0, 'free': 0, 'used': 0}

    try:
      # Hailo doesn't expose detailed memory info
      # Return estimated values
      return {
        'total': 512 * 1024 * 1024,  # 512MB
        'free': 256 * 1024 * 1024,    # Estimate
        'used': 256 * 1024 * 1024     # Estimate
      }
    except Exception:
      return {'total': 0, 'free': 0, 'used': 0}

  def set_power_mode(self, mode: str) -> None:
    """Set NPU power mode."""
    # Hailo doesn't support software power mode switching

  def shutdown(self) -> None:
    """Shutdown Hailo accelerator."""
    # Unload all models
    for _handle_id in list(self._loaded_models.keys()):
      try:
        self.unload_model(ModelHandle(None, None))
      except Exception:
        pass

    self._loaded_models.clear()

    # Close device
    if self._device:
      try:
        self._device.release()
      except Exception:
        pass
      self._device = None

    self._initialized = False
