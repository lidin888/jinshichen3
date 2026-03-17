"""RKNN NPU inference runner and conversion utilities for RK3588/RK3576."""

import argparse
import numpy as np
from pathlib import Path
from collections.abc import Iterable

try:
  from rknnlite.api import RKNNLite

  RKNN_AVAILABLE = True
except ImportError:
  print("⚠️ RKNNLite not available - install rknn-toolkit-lite2")
  RKNNLite = None
  RKNN_AVAILABLE = False


def get_host_platform() -> str:
  """Detect Rockchip SoC variant from device tree compatible string.

  Returns one of:
    'rk3588'    — RK3588 (LubanCat-5 BTB, base platform)
    'rk3588s2'  — RK3588S2 (LubanCat-5 BTB rev2, same NPU)
    'rk3576'    — RK3576 (RPDZKJ RongPin, premium platform)
    'unknown'   — not running on a supported Rockchip device

  Note: rk3588s2 must be checked before rk3588 to avoid prefix collision.
  """
  try:
    compatible = Path("/proc/device-tree/compatible").read_bytes().decode("utf-8", errors="ignore").lower()
    if "rk3576" in compatible:
      return "rk3576"
    if "rk3588s2" in compatible:
      return "rk3588s2"
    if "rk3588" in compatible:
      return "rk3588"
  except Exception:
    pass
  return "unknown"


def get_rknn_target_platform(host: str | None = None) -> str:
  """Map host SoC variant to RKNN toolkit target_platform string.

  RK3588, RK3588S2 all share the same 6-TOPS NPU architecture → 'rk3588'.
  RK3576 has a different NPU → 'rk3576'.
  """
  h = host or get_host_platform()
  if h == "rk3576":
    return "rk3576"
  if h in ("rk3588", "rk3588s2"):
    return "rk3588"
  return "rk3588"  # safe default


HOST_PLATFORM = get_host_platform()


class RKNNRunner:
  """RKNN NPU inference runner for openpilot."""

  def __init__(self, model_path: str, use_npu_cores: str = "all", input_keys: Iterable[str] | None = None):
    """Initialize RKNN runner.

    Args:
        model_path: Path to .rknn model file
        use_npu_cores: NPU cores to use - 'all', '0', '0,1', etc.
    """
    self.model_path = Path(model_path)
    self.runner = None
    default_keys = ['input_imgs', 'big_input_imgs', 'desire', 'traffic_convention', 'lateral_control_params', 'prev_desired_curv', 'features_buffer']
    self.input_keys = list(input_keys) if input_keys is not None else default_keys
    self.is_initialized = False

    if not RKNN_AVAILABLE:
      raise ImportError("RKNNLite not available - install rknn-toolkit-lite2")

    if not self.model_path.exists():
      raise FileNotFoundError(f"RKNN model not found: {model_path}")

    self._initialize_rknn(use_npu_cores)

  def _initialize_rknn(self, use_npu_cores: str):
    """Initialize RKNN runtime."""
    try:
      # Initialize RKNNLite
      self.runner = RKNNLite(verbose=False)

      # Load RKNN model
      ret = self.runner.load_rknn(str(self.model_path))
      if ret != 0:
        raise RuntimeError(f"Failed to load RKNN model: {self.model_path}")

      # Initialize runtime with NPU cores
      if use_npu_cores == "all":
        core_mask = RKNNLite.NPU_CORE_ALL
      else:
        # Parse specific cores like "0,1,2"
        core_mask = self._parse_core_mask(use_npu_cores)

      ret = self.runner.init_runtime(core_mask=core_mask)
      if ret != 0:
        raise RuntimeError(f"Failed to initialize RKNN runtime with cores: {use_npu_cores}")

      self.is_initialized = True
      print(f"✅ RKNN runtime initialized: {self.model_path.name} on cores {use_npu_cores}")

    except Exception as e:
      print(f"❌ RKNN initialization failed: {e}")
      raise

  def _parse_core_mask(self, use_npu_cores: str) -> int:
    """Parse NPU core specification into core mask"""
    if use_npu_cores == "all":
      return RKNNLite.NPU_CORE_ALL
    elif use_npu_cores == "0":
      return RKNNLite.NPU_CORE_0
    elif use_npu_cores == "1":
      return RKNNLite.NPU_CORE_1
    elif use_npu_cores == "2":
      return RKNNLite.NPU_CORE_2
    elif "," in use_npu_cores:
      # Multiple cores - combine masks
      cores = [int(c.strip()) for c in use_npu_cores.split(",")]
      core_mask = 0
      for core in cores:
        if core == 0:
          core_mask |= RKNNLite.NPU_CORE_0
        elif core == 1:
          core_mask |= RKNNLite.NPU_CORE_1
        elif core == 2:
          core_mask |= RKNNLite.NPU_CORE_2
      return core_mask
    else:
      return RKNNLite.NPU_CORE_ALL

  def prepare_inputs(
    self,
    imgs_cl: dict[str, any] | None = None,
    numpy_inputs: dict[str, np.ndarray] | None = None,
    frames: dict[str, any] | None = None,
    input_shapes: dict[str, tuple] | None = None,
    ) -> dict[str, np.ndarray]:
    """Prepare inputs for RKNN inference."""
    inputs: dict[str, np.ndarray] = {}
    imgs_cl = imgs_cl or {}
    numpy_inputs = numpy_inputs or {}
    frames = frames or {}
    input_shapes = input_shapes or {}

    # Initialize persistent buffers if needed
    if not hasattr(self, '_input_buffers'):
      self._input_buffers = {}

    # Process image inputs
    for key in imgs_cl:
      if self.input_keys and key not in self.input_keys:
        continue
      frame = frames.get(key)
      shape = input_shapes.get(key)
      if frame is None or shape is None:
        continue

      # Pre-allocate buffer if missing or shape changed
      if key not in self._input_buffers or self._input_buffers[key].shape != shape:
        self._input_buffers[key] = np.zeros(shape, dtype=np.uint8)

      # Direct copy into persistent buffer if possible, otherwise efficient copy
      # Note: buffer_from_cl returns a new buffer, so we use it directly if it matches
      # but we avoid the extra reshape/astype overhead if we can.

      # Optimization: Use the CL buffer directly if it's already a numpy array of correct type
      # Otherwise, minimize copies.
      raw_data = frame.buffer_from_cl(imgs_cl[key])

      # Validate size
      expected_size = int(np.prod(shape))
      if raw_data.size != expected_size:
        raise ValueError(f"Shape mismatch for {key}: buffer size {raw_data.size} != shape {shape}")

      # Zero-copy reshape if possible
      inputs[key] = raw_data.reshape(shape)

      # Ensure uint8 (usually is, but astype(copy=False) ensures no copy if already correct)
      if inputs[key].dtype != np.uint8:
        inputs[key] = inputs[key].astype(np.uint8, copy=False)

    # Add numpy inputs
    for key, value in numpy_inputs.items():
      if self.input_keys and key not in self.input_keys:
        continue
      inputs[key] = value.astype(np.float32, copy=False)

    # Store for sunnypilot-pc compatible API
    self._prepared_inputs = inputs

    return inputs

  def run_inference(self, inputs: dict[str, np.ndarray]) -> np.ndarray:
    """Run RKNN inference."""
    if not self.is_initialized:
      raise RuntimeError("RKNN runner not initialized")

    try:
      missing = [key for key in self.input_keys if key not in inputs]
      if missing:
        raise ValueError(f"Missing RKNN inputs: {missing}")

      # Prepare input list in correct order
      input_list = [inputs[key] for key in self.input_keys if key in inputs]

      if not input_list:
        raise ValueError("No valid inputs provided for inference")

      # Run inference
      model_outputs = self.runner.inference(inputs=input_list, data_format=None)

      if not model_outputs or len(model_outputs) == 0:
        raise RuntimeError("RKNN inference returned empty results")

      # Validate output dimensions
      output = model_outputs[0]
      if output.size == 0:
        raise RuntimeError("RKNN inference returned zero-size output")

      # Return flattened output
      return output.flatten()

    except Exception as e:
      print(f"❌ RKNN inference failed: {e}")
      raise

  def run_model(self):
    """Compatible API method"""
    # This provides the exact API that is expected by common callers
    if not hasattr(self, '_prepared_inputs'):
      raise RuntimeError("Inputs not prepared - call prepare_inputs first")

    return self.run_inference(self._prepared_inputs)

  def get_model_info(self) -> dict:
    """Get RKNN model information"""
    if not self.is_initialized:
      return {"error": "Model not initialized"}

    try:
      # Get basic model info
      info = {
        "model_path": str(self.model_path),
        "model_size_mb": self.model_path.stat().st_size / (1024 * 1024),
        "input_keys": self.input_keys,
        "status": "initialized" if self.is_initialized else "not_initialized",
      }

      return info

    except Exception as e:
      return {"error": f"Failed to get model info: {e}"}

  def benchmark_inference(self, inputs: dict[str, np.ndarray], iterations: int = 10) -> dict:
    """Benchmark RKNN inference performance"""
    if not self.is_initialized:
      raise RuntimeError("RKNN runner not initialized")

    import time

    # Warmup runs
    for _ in range(3):
      try:
        self.run_inference(inputs)
      except Exception:
        pass  # Warmup failures are non-fatal

    # Benchmark runs
    times = []
    successful_runs = 0

    for i in range(iterations):
      try:
        start_time = time.monotonic()
        self.run_inference(inputs)
        end_time = time.monotonic()

        times.append((end_time - start_time) * 1000)  # Convert to milliseconds
        successful_runs += 1

      except Exception as e:
        print(f"❌ Benchmark run {i + 1} failed: {e}")

    if successful_runs == 0:
      return {"error": "All benchmark runs failed"}

    return {
      "successful_runs": successful_runs,
      "total_runs": iterations,
      "avg_inference_time_ms": sum(times) / len(times),
      "min_inference_time_ms": min(times),
      "max_inference_time_ms": max(times),
      "fps_estimate": 1000.0 / (sum(times) / len(times)) if times else 0,
    }

  def release(self):
    """Release RKNN resources"""
    if self.runner:
      try:
        self.runner.release()
        print("✅ RKNN runner released")
      except Exception as e:
        print(f"⚠️ Error releasing RKNN runner: {e}")
      finally:
        self.runner = None
        self.is_initialized = False

  def __del__(self):
    """Cleanup on destruction"""
    self.release()


class RKNNModelConverter:
  """Convert ONNX models to RKNN format."""

  @staticmethod
  def convert_model(onnx_path: str, rknn_path: str, dataset_path: str | None = None, do_quantization: bool = True, optimization_level: int = 3) -> bool:
    """Convert ONNX model to RKNN format."""
    try:
      from rknn.api import RKNN
    except ImportError:
      print("❌ RKNN toolkit not available for model conversion")
      return False

    try:
      # Initialize RKNN
      rknn = RKNN(verbose=False, verbose_file='./rknn_convert.log')

      # Configuration — auto-detect target platform from device tree
      target = get_rknn_target_platform()
      print(f"🔧 Configuring RKNN model for {target}...")
      ret = rknn.config(
        quantized_algorithm='kl_divergence' if do_quantization else None,
        target_platform=target,
        optimization_level=optimization_level,
        custom_string='eop_v1.0',
      )
      if ret != 0:
        print("❌ RKNN config failed")
        return False

      # Load ONNX model
      print("📥 Loading ONNX model...")
      ret = rknn.load_onnx(model=onnx_path)
      if ret != 0:
        print("❌ ONNX load failed")
        return False

      # Build model
      print("🔨 Building RKNN model...")
      ret = rknn.build(do_quantization=do_quantization, dataset=dataset_path)
      if ret != 0:
        print("❌ RKNN build failed")
        return False

      # Export RKNN model
      print("💾 Exporting RKNN model...")
      ret = rknn.export_rknn(rknn_path)
      if ret != 0:
        print("❌ RKNN export failed")
        return False

      # Cleanup
      rknn.release()

      print(f"✅ RKNN model conversion successful: {rknn_path}")
      return True

    except Exception as e:
      print(f"❌ RKNN conversion failed: {e}")
      return False


def main() -> int:
  parser = argparse.ArgumentParser(description="RKNN utilities for openpilot")
  parser.add_argument("--convert", nargs=2, metavar=("ONNX", "RKNN"), help="Convert an ONNX model to RKNN format")
  parser.add_argument("--dataset", help="Calibration dataset file for quantization")
  parser.add_argument("--no-quant", action="store_true", help="Disable RKNN quantization during conversion")
  parser.add_argument("--info", metavar="RKNN", help="Print metadata about an RKNN model")

  args = parser.parse_args()

  if args.convert:
    onnx_path, rknn_path = args.convert
    success = RKNNModelConverter.convert_model(
      onnx_path,
      rknn_path,
      dataset_path=args.dataset,
      do_quantization=not args.no_quant,
    )
    return 0 if success else 1

  if args.info:
    rknn_file = Path(args.info)
    if not rknn_file.exists():
      print(f"❌ RKNN model not found: {rknn_file}")
      return 1

    try:
      runner = RKNNRunner(str(rknn_file))
      info = runner.get_model_info()
      runner.release()
      print(f"📊 {rknn_file}: {info}")
      return 0
    except Exception as e:
      print(f"❌ Failed to read RKNN model info: {e}")
      return 1

  parser.print_help()
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
