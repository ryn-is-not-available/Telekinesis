def clamp(value, low, high):
    return max(low, min(value, high))


def toActiveRegion(v, margin):
    """Stretch the central part of the frame to 0..1; outside it, saturate."""
    return clamp((v - margin) / (1 - 2 * margin), 0.0, 1.0)


def toScreen(v, screen_size):
    """0..1 -> pixel in [1, size - 2], clear of PyAutoGUI's fail-safe corners."""
    return round(1 + v * (screen_size - 3))
