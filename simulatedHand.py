"""A synthetic hand, for the tests and the demo animation. No webcam needed."""
import math

# 21 landmarks in palm lengths, wrist at the origin, y pointing down.
OPEN = [(0, 0), (-.25, -.2), (-.5, -.45), (-.68, -.7), (-.8, -.92),
        (-.28, -.95), (-.36, -1.4), (-.4, -1.65), (-.43, -1.88),
        (0, -1), (0, -1.5), (0, -1.8), (0, -2.05),
        (.22, -.93), (.28, -1.37), (.31, -1.63), (.34, -1.85),
        (.42, -.78), (.53, -1.1), (.59, -1.3), (.64, -1.5)]

PINCH = OPEN[:2] + [(-.46, -.5), (-.44, -.85), (-.3, -1.12)] + OPEN[5:10] + [
    (-.08, -1.42), (-.2, -1.35), (-.27, -1.14)] + OPEN[13:]

FIST = [(0, 0), (-.25, -.22), (-.45, -.5), (-.3, -.75), (-.05, -.72),
        (-.28, -.95), (-.3, -1.12), (-.27, -.85), (-.24, -.68),
        (0, -1), (-.02, -1.18), (0, -.88), (0, -.68),
        (.22, -.93), (.23, -1.1), (.22, -.83), (.2, -.65),
        (.42, -.78), (.43, -.95), (.4, -.73), (.36, -.58)]

# Index finger raised, the others folded.
POINT = FIST[:5] + OPEN[5:9] + FIST[9:]


def blend(a, b, t):
    """The pose t (0..1) of the way from a to b."""
    return [(ax + (bx - ax) * t, ay + (by - ay) * t) for (ax, ay), (bx, by) in zip(a, b)]


def place(pose, wrist, palm=80, angle=0):
    """Put a pose in the image: wrist in pixels, palm length in pixels, degrees."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [(wrist[0] + palm * (x * c - y * s), wrist[1] + palm * (x * s + y * c))
            for x, y in pose]
