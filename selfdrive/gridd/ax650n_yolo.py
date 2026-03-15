"""
AX650N PCIe Accelerator YOLO Inference for gridd.

Provides high-performance object detection using the AX650N (72 TOPS) PCIe card.
Falls back gracefully if AX650N is not available.

Usage:
    detector = AX650NDetector()
    if detector.available:
        detections = detector.infer(frame)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class Detection:
    """Object detection result."""
    bbox: tuple[float, float, float, float]  # x1, y1, x2, y2
    score: float
    label: str
    cls_id: int
    mask: np.ndarray | None = None  # Optional segmentation mask
    has_mask: bool = False


class AX650NDetector:
    """
    YOLO object detector using AX650N PCIe accelerator.
    
    Model path: /data/models/yolo_ax650n.axmodel (or .onnx/.rknn converted)
    """

    # Default model paths to try
    MODEL_PATHS = [
        "/data/models/yolo_ax650n.axmodel",
        "/data/models/yolov8s.axmodel",
        "/data/models/yolo_ax650n.onnx",
    ]

    # COCO class names (80 classes)
    COCO_CLASSES = [
        "person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck", "boat",
        "traffic light", "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat",
        "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "backpack",
        "umbrella", "handbag", "tie", "suitcase", "frisbee", "skis", "snowboard", "sports ball",
        "kite", "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket",
        "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple",
        "sandwich", "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake",
        "chair", "couch", "potted plant", "bed", "dining table", "toilet", "tv", "laptop",
        "mouse", "remote", "keyboard", "cell phone", "microwave", "oven", "toaster", "sink",
        "refrigerator", "book", "clock", "vase", "scissors", "teddy bear", "hair drier",
        "toothbrush"
    ]

    def __init__(self, model_path: str | Path | None = None):
        """
        Initialize AX650N detector.
        
        Args:
            model_path: Path to AX650N model file. If None, tries default paths.
        """
        self._model_path = self._resolve_model_path(model_path)
        self._npu = None
        self._model = None
        self._initialized = False

        if self._model_path is None:
            logger.debug("AX650N: No model file found")
            return

        self._init_npu()

    def _resolve_model_path(self, model_path: str | Path | None) -> Path | None:
        """Resolve model path from provided or defaults."""
        if model_path is not None:
            path = Path(model_path)
            if path.exists():
                return path
            return None

        for path_str in self.MODEL_PATHS:
            path = Path(path_str)
            if path.exists():
                return path
        return None

    def _init_npu(self) -> None:
        """Initialize AX650N NPU via hardware abstraction."""
        try:
            from openpilot.system.hardware import HARDWARE

            # Check if PCIe accelerator is available
            if not HARDWARE.has_pcie_accelerator():
                logger.debug("AX650N: No PCIe accelerator detected")
                return

            # Get PCIe NPU HAL
            self._npu = HARDWARE.get_pcie_npu_hal()
            logger.info(f"AX650N: PCIe NPU initialized: {self._npu.get_capabilities()}")

            # Load model
            from openpilot.common.hardware.hal.npu import ModelConfig
            config = ModelConfig(
                input_shape=(1, 3, 640, 640),
                output_shape=(1, 84, 8400),  # YOLOv8 output
                precision="INT8",
            )
            self._model = self._npu.load_model(str(self._model_path), config)
            self._initialized = True

            logger.info(f"AX650N: Model loaded from {self._model_path}")

        except Exception as e:
            logger.warning(f"AX650N: Failed to initialize: {e}")
            self._npu = None
            self._model = None
            self._initialized = False

    @property
    def available(self) -> bool:
        """Check if detector is ready for inference."""
        return self._initialized and self._npu is not None and self._model is not None

    def _preprocess(self, frame: np.ndarray) -> np.ndarray:
        """Preprocess frame for YOLO inference.
        
        Args:
            frame: BGR image (H, W, 3)
            
        Returns:
            Preprocessed array (1, 3, 640, 640)
        """
        # Resize to 640x640
        input_size = (640, 640)
        resized = cv2.resize(frame, input_size)

        # BGR to RGB
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)

        # Normalize to 0-1
        normalized = rgb.astype(np.float32) / 255.0

        # HWC to CHW
        transposed = np.transpose(normalized, (2, 0, 1))

        # Add batch dimension
        batched = np.expand_dims(transposed, 0)

        return batched

    def _postprocess(
        self,
        outputs: dict[str, np.ndarray],
        orig_shape: tuple[int, int],
        conf_threshold: float = 0.25,
        iou_threshold: float = 0.45,
    ) -> list[Detection]:
        """Postprocess YOLO outputs to detections.
        
        Args:
            outputs: NPU output tensors
            orig_shape: Original frame shape (H, W)
            conf_threshold: Confidence threshold
            iou_threshold: NMS IoU threshold
            
        Returns:
            List of Detection objects
        """
        # YOLOv8 output: (1, 84, 8400) where 84 = 4 (box) + 80 (classes)
        output = outputs.get("output_0", outputs.get("output", None))
        if output is None:
            return []

        # Handle different output shapes
        if output.ndim == 3:
            # (1, 84, 8400) -> (8400, 84)
            predictions = output[0].T
        else:
            predictions = output

        # Extract boxes, scores, classes
        boxes = predictions[:, :4]  # xywh center format
        scores = predictions[:, 4:]  # class probabilities

        # Get max class score for each prediction
        class_scores = np.max(scores, axis=1)
        class_ids = np.argmax(scores, axis=1)

        # Filter by confidence
        mask = class_scores > conf_threshold
        boxes = boxes[mask]
        class_scores = class_scores[mask]
        class_ids = class_ids[mask]

        if len(boxes) == 0:
            return []

        # Convert xywh center to xyxy corners
        xyxy = np.zeros_like(boxes)
        xyxy[:, 0] = boxes[:, 0] - boxes[:, 2] / 2  # x1
        xyxy[:, 1] = boxes[:, 1] - boxes[:, 3] / 2  # y1
        xyxy[:, 2] = boxes[:, 0] + boxes[:, 2] / 2  # x2
        xyxy[:, 3] = boxes[:, 1] + boxes[:, 3] / 2  # y2

        # Scale boxes to original image size
        input_h, input_w = 640, 640
        orig_h, orig_w = orig_shape
        scale_x = orig_w / input_w
        scale_y = orig_h / input_h

        xyxy[:, 0] *= scale_x
        xyxy[:, 2] *= scale_x
        xyxy[:, 1] *= scale_y
        xyxy[:, 3] *= scale_y

        # Apply NMS
        indices = self._nms(xyxy, class_scores, iou_threshold)

        detections: list[Detection] = []
        for i in indices:
            cls_id = int(class_ids[i])
            detections.append(Detection(
                bbox=(float(xyxy[i, 0]), float(xyxy[i, 1]),
                      float(xyxy[i, 2]), float(xyxy[i, 3])),
                score=float(class_scores[i]),
                label=self.COCO_CLASSES[cls_id] if cls_id < len(self.COCO_CLASSES) else f"class_{cls_id}",
                cls_id=cls_id,
                mask=None,
                has_mask=False,
            ))

        return detections

    def _nms(
        self,
        boxes: np.ndarray,
        scores: np.ndarray,
        iou_threshold: float,
    ) -> list[int]:
        """Apply Non-Maximum Suppression.
        
        Args:
            boxes: Array of boxes in xyxy format (N, 4)
            scores: Confidence scores (N,)
            iou_threshold: IoU threshold for suppression
            
        Returns:
            Indices of kept boxes
        """
        # Sort by score descending
        indices = np.argsort(scores)[::-1]
        keep: list[int] = []

        while len(indices) > 0:
            current = indices[0]
            keep.append(int(current))

            if len(indices) == 1:
                break

            # Compute IoU with remaining boxes
            current_box = boxes[current]
            other_boxes = boxes[indices[1:]]

            ious = self._compute_iou(current_box, other_boxes)

            # Keep boxes with IoU below threshold
            mask = ious <= iou_threshold
            indices = indices[1:][mask]

        return keep

    def _compute_iou(self, box: np.ndarray, boxes: np.ndarray) -> np.ndarray:
        """Compute IoU between one box and multiple boxes.
        
        Args:
            box: Single box (4,)
            boxes: Multiple boxes (N, 4)
            
        Returns:
            IoU values (N,)
        """
        # Intersection
        x1 = np.maximum(box[0], boxes[:, 0])
        y1 = np.maximum(box[1], boxes[:, 1])
        x2 = np.minimum(box[2], boxes[:, 2])
        y2 = np.minimum(box[3], boxes[:, 3])

        inter_w = np.maximum(0, x2 - x1)
        inter_h = np.maximum(0, y2 - y1)
        inter = inter_w * inter_h

        # Union
        area_box = (box[2] - box[0]) * (box[3] - box[1])
        area_boxes = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
        union = area_box + area_boxes - inter

        return inter / (union + 1e-6)

    def infer(self, frame: np.ndarray, conf_threshold: float = 0.25) -> list[Detection]:
        """
        Run YOLO inference on frame.
        
        Args:
            frame: BGR image (H, W, 3)
            conf_threshold: Confidence threshold
            
        Returns:
            List of Detection objects
        """
        if not self.available:
            return []

        try:
            import cv2

            # Preprocess
            input_tensor = self._preprocess(frame)

            # Run inference
            from openpilot.common.hardware.hal.npu import InferenceConfig
            config = InferenceConfig()
            result = self._npu.inference(self._model, {"input": input_tensor}, config)

            # Postprocess
            detections = self._postprocess(
                result.outputs,
                (frame.shape[0], frame.shape[1]),
                conf_threshold,
            )

            return detections

        except Exception as e:
            logger.warning(f"AX650N inference failed: {e}")
            return []

    def __del__(self):
        """Cleanup resources."""
        if self._model is not None and self._npu is not None:
            try:
                self._npu.unload_model(self._model)
            except Exception:
                pass
