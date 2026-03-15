"""
Helper class for inference using SceneSeg neural network.
Optimized for RK3588 NPU (6 TOPS) - Lite version.
"""

from __future__ import annotations
import numpy as np
from pathlib import Path
from openpilot.selfdrive.modeld.runners.rknn_runner import RKNNRunner
from openpilot.common.swaglog import cloudlog

class SceneSegInfer:
  """
  SceneSeg handles general foreground segmentation.
  Used to detect ANY object on the road by identifying non-road pixels
  that have significant height/disparity in the stereo map.
  """

  def __init__(self, model_path: str | Path | None = None):
    # Prefer the 'lite' version to stay within 6 TOPS budget
    self.model_path = Path(model_path) if model_path else Path(__file__).parent.parent / "models/sceneseg_lite_rk3588.rknn"
    self.runner = None
    self.is_initialized = False

    if self.model_path.exists():
      try:
        # Core 1: modeld=0, SceneSeg=1, policy=2
        self.runner = RKNNRunner(str(self.model_path), use_npu_cores="1")
        self.is_initialized = True
        cloudlog.info(f"✅ SceneSeg Lite initialized on NPU Core 1")
      except Exception as e:
        cloudlog.error(f"❌ SceneSeg init failed: {e}")
    else:
      cloudlog.warning(f"⚠️ SceneSeg model missing: {self.model_path}")

  def infer(self, image: np.ndarray) -> np.ndarray | None:
    """
    Returns a binary mask where 1 = Potential Obstacle (Foreground).
    """
    if not self.is_initialized or self.runner is None:
      return None

    try:
      inputs = self.runner.prepare_inputs(numpy_inputs={'input': image})
      outputs = self.runner.run_inference(inputs)
      
      # For VisionPilot style SceneSeg:
      # Classes 11-18 are usually dynamic objects (Cityscapes)
      # We simplify this to a 'foreground' mask
      if outputs.ndim == 4: # [1, C, H, W]
        # Classes: car, person, bike, truck, bus, etc.
        mask = np.argmax(outputs[0], axis=0)
        return (mask >= 11).astype(np.uint8) 
      return (outputs >= 11).astype(np.uint8)
      
    except Exception as e:
      cloudlog.error(f"SceneSeg inference failed: {e}")
      return None
