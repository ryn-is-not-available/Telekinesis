from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

MODEL_PATH = Path(__file__).with_name("hand_landmarker.task")


class HandTracker:
    """Finds one hand per frame. Use it as a context manager to free the model."""

    def __init__(self, model_path=MODEL_PATH):
        options = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(model_path)),
            # VIDEO mode follows the hand between frames instead of searching
            # the whole image for a palm every time.
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
        )
        self.detector = vision.HandLandmarker.create_from_options(options)
        self.last_ms = -1

    def findHand(self, img, now):
        """Returns 21 (x, y) points in pixels, or None. now: seconds."""
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        self.last_ms = max(self.last_ms + 1, int(now * 1000))   # must increase
        result = self.detector.detect_for_video(image, self.last_ms)
        if not result.hand_landmarks:
            return None
        h, w = img.shape[:2]
        return [(p.x * w, p.y * h) for p in result.hand_landmarks[0]]

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.detector.close()
