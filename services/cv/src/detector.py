"""YOLO-based enemy and crosshair detection."""

import os
import sys
import cv2
import numpy as np
from ultralytics import YOLO

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config
from services.logging import configure_logging, get_logger

configure_logging()
logger = get_logger("services.cv.detector")


class Detector:
    def __init__(self):
        if os.path.exists(config.MODEL_PATH):
            self.model = YOLO(config.MODEL_PATH)
            self._fallback = False
            logger.info("Loaded custom weights: %s", config.MODEL_PATH)
        else:
            self.model = YOLO(config.FALLBACK_MODEL)
            self._fallback = True
            logger.warning(
                "Custom weights not found at '%s'. Falling back to %s — COCO 'person' class mapped to 'enemy'.",
                config.MODEL_PATH,
                config.FALLBACK_MODEL,
            )

        self.conf = config.CONFIDENCE_THRESHOLD
        self.iou  = config.IOU_THRESHOLD
        self.device = config.DEVICE or None

    def detect(self, frame: np.ndarray) -> list[dict]:
        """Run YOLO on a frame, return list of detection dicts."""
        results = self.model(
            frame,
            conf=self.conf,
            iou=self.iou,
            device=self.device,
            verbose=False,
        )[0]

        # COCO class IDs for person (0) and relevant objects when using fallback model
        _FALLBACK_PERSON_IDS = {0}   # COCO: 0 = person

        detections = []
        for box in results.boxes:
            cls_id = int(box.cls[0])
            conf   = float(box.conf[0])
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            cx = (x1 + x2) / 2
            cy = (y1 + y2) / 2

            label = self.model.names[cls_id]

            # Fallback COCO model: map "person" → "enemy" so the pipeline works
            # without custom weights. All persons treated as enemies.
            if self._fallback:
                if cls_id not in _FALLBACK_PERSON_IDS:
                    continue
                label = "enemy"
                cls_id = 0

            detections.append({
                "class_id": cls_id,
                "label":    label,
                "conf":     conf,
                "bbox":     (x1, y1, x2, y2),
                "center":   (cx, cy),
            })

        return detections
