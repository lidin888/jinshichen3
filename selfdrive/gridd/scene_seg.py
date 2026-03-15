from openpilot.selfdrive.modeld.vision.vision_pilot.scene_seg_infer import SceneSegInfer
import numpy as np
import cv2  # noqa: F401


class SceneSeg:
    def __init__(self):
        self._model = SceneSegInfer()

    @property
    def available(self) -> bool:
        return self._model.is_initialized

    def infer(self, bgr_frame: np.ndarray) -> 'np.ndarray | None':
        return self._model.infer(bgr_frame)
