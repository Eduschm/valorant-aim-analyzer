"""HSV-based crosshair detection — no YOLO/ultralytics dependency."""

import os
import sys
import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
import config


class CrosshairDetector:
    """
    Finds the crosshair via HSV color masking in the center of the frame.
    Works best with the default Valorant crosshair (cyan/white).
    For custom crosshair colors, update CROSSHAIR_HSV_* in config.py.
    """

    def __init__(self):
        self.lower = np.array(config.CROSSHAIR_HSV_LOWER)
        self.upper = np.array(config.CROSSHAIR_HSV_UPPER)
        self.region = config.CROSSHAIR_SEARCH_REGION

    def detect(self, frame: np.ndarray) -> tuple[float, float] | None:
        h, w = frame.shape[:2]
        margin_x = int(w * self.region)
        margin_y = int(h * self.region)
        cx_frame = w // 2
        cy_frame = h // 2

        x1 = cx_frame - margin_x
        y1 = cy_frame - margin_y
        x2 = cx_frame + margin_x
        y2 = cy_frame + margin_y

        roi = frame[y1:y2, x1:x2]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.lower, self.upper)

        # Morphological cleanup
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            # Fall back to frame center — crosshair is always roughly centered
            return (float(cx_frame), float(cy_frame))

        # Pick largest blob near frame center
        best = max(contours, key=cv2.contourArea)
        M = cv2.moments(best)
        if M["m00"] == 0:
            return (float(cx_frame), float(cy_frame))

        bx = int(M["m10"] / M["m00"]) + x1
        by = int(M["m01"] / M["m00"]) + y1
        return (float(bx), float(by))
