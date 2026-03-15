"""
PPLiteSeg wrapper for gridd — road segmentation on NPU Core 1.

Runs on RK3588 on-chip NPU Core 1, shared with SceneSeg:
  Core 0 → modeld/driving_vision    (2.0 TOPS, exclusive)
  Core 1 → SceneSeg + PP-LiteSeg   (1.0 + 0.5 = 1.5 TOPS)
  Core 2 → policy + YOLO-road + YOLO-stereo_right (1.3 TOPS)

Model file: pp_liteseg_320_rk3588.rknn  (320×320 input for Core 1 budget)
If model file missing, road_mask is None and gridd uses depth-only BEV detection.
"""
from __future__ import annotations

import logging
from pathlib import Path
import numpy as np

from openpilot.selfdrive.modeld.runners.rknn_runner import RKNNRunner
from openpilot.common.swaglog import cloudlog

logger = logging.getLogger(__name__)

ROAD_CLASS_IDS = {0}  # Cityscapes class 0 = road

_MODEL_SEARCH = [
  Path("/data/models/pp_liteseg_320_rk3588.rknn"),
  Path("/data/models/pp_liteseg_rk3588.rknn"),
  Path(__file__).parents[2] / "modeld/models/pp_liteseg_320_rk3588.rknn",
  Path(__file__).parents[2] / "modeld/models/pp_liteseg_rk3588.rknn",
]


def _find_model() -> Path | None:
  for p in _MODEL_SEARCH:
    if p.exists():
      return p
  return None


class PPLiteSeg:
  """Road segmentation specialist — RKNN Core 1, 320×320 input."""

  def __init__(self) -> None:
    self._runner: RKNNRunner | None = None
    model_path = _find_model()

    if model_path is None:
      cloudlog.warning("PPLiteSeg: model not found — road_mask will be None (depth-only BEV)")
      return

    try:
      # Core 1: shared with SceneSeg (1.5 TOPS total fits within 2 TOPS budget)
      self._runner = RKNNRunner(str(model_path), use_npu_cores="1")
      cloudlog.info(f"PPLiteSeg initialized on NPU Core 1: {model_path.name}")
    except Exception as e:
      cloudlog.error(f"PPLiteSeg init failed: {e}")
      self._runner = None

  @property
  def available(self) -> bool:
    return self._runner is not None

  def infer(self, bgr_frame: np.ndarray) -> np.ndarray | None:
    if self._runner is None:
      return None
    try:
      inputs = self._runner.prepare_inputs(numpy_inputs={'input': bgr_frame})
      output = self._runner.run_inference(inputs)
      # output shape: [1, C, H, W] or [H, W]
      if output.ndim == 4:
        seg = np.argmax(output[0], axis=0)
      elif output.ndim == 3:
        seg = np.argmax(output, axis=0)
      else:
        seg = output
      return np.isin(seg, list(ROAD_CLASS_IDS)).astype(np.uint8)
    except Exception as e:
      cloudlog.error(f"PPLiteSeg inference failed: {e}")
      return None
