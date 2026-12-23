"""Draws the tracked hand and the current gesture on the preview window."""
import cv2

import config
from gestureEngine import Mode
from landmarks import CONNECTIONS, Landmark

COLORS = {   # BGR
    Mode.NO_HAND: (150, 150, 150),
    Mode.POINT: (235, 235, 235),
    Mode.PINCH: (90, 190, 255),
    Mode.DRAG: (90, 190, 255),
    Mode.FIST: (120, 120, 255),
}


def draw(img, hand, engine, last_action, fps):
    h, w = img.shape[:2]
    color = COLORS[engine.mode]
    m = config.ACTIVE_MARGIN
    cv2.rectangle(img, (int(m * w), int(m * h)), (int((1 - m) * w), int((1 - m) * h)),
                  (110, 110, 110), 1, cv2.LINE_AA)

    if hand is not None:
        points = [(int(x), int(y)) for x, y in hand]
        for a, b in CONNECTIONS:
            cv2.line(img, points[a], points[b], color, 2, cv2.LINE_AA)
        for p in points:
            cv2.circle(img, p, 4, color, cv2.FILLED, cv2.LINE_AA)
        if engine.mode is Mode.FIST:
            start = tuple(int(v) for v in engine.grab_point)
            cv2.arrowedLine(img, start, points[Landmark.WRIST], (255, 255, 255), 2, cv2.LINE_AA)

    text = engine.mode.name.replace("_", " ")
    if last_action:
        text += "  >  " + last_action.name.replace("_", " ")
    for thickness, c in ((4, (0, 0, 0)), (1, color)):    # outline, then text
        cv2.putText(img, text, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, c, thickness, cv2.LINE_AA)
        cv2.putText(img, f"{fps:.0f} fps", (w - 90, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.6, c,
                    thickness, cv2.LINE_AA)
