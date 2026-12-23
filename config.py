"""Every tunable value in one place.

Distances marked "palms" are multiples of the size of the hand in the image, so
gestures feel the same whether you sit 40 cm or 1.5 m from the camera.
"""

# Camera
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
FRAME_RATE = 30

# Pointer
ACTIVE_MARGIN = 0.3        # ignored border on each side of the frame (0..0.5)
SMOOTHING_MIN_CUTOFF = 1.0  # Hz; lower = steadier when the hand is still
SMOOTHING_BETA = 6.0       # higher = less lag when the hand moves fast

# Pinch (thumb tip to middle finger tip)
PINCH_CLOSE = 0.35         # palms; closer than this starts a pinch
PINCH_OPEN = 0.50          # palms; further than this ends it
DRAG_HOLD = 0.35           # s; a pinch held this long becomes a drag
DRAG_MOVE = 0.06           # screen fraction; so does a pinch that moves this far

# Fist and pull
FIST_HOLD = 0.08           # s; how long a fist must be seen before it counts
PULL_THRESHOLD = 0.5       # palms the fist must travel to trigger an action
COOLDOWN = 0.8             # s; minimum time between two pull actions

# Tracking
LOST_GRACE = 0.2           # s; tracking gaps shorter than this are ignored

# Pull direction -> hotkey (Windows)
HOTKEYS = {
    "PULL_RIGHT": ("alt", "tab"),
    "PULL_LEFT": ("win", "tab"),
    "PULL_DOWN": ("win", "d"),
    "PULL_UP": ("win", "d"),
}
