"""Renders assets/demo.gif: a simulated hand driving the real gesture engine.

The hand is scripted; everything it causes is not. The poses go through the same
GestureEngine as webcam landmarks, and the desktop on the right only reacts to
the results. Needs ffmpeg and cairo.

    python scripts/render_demo.py
"""
import math
import random
import subprocess
import sys
from pathlib import Path

import cairocffi as cairo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import config  # noqa: E402
from gestureEngine import Action, GestureEngine, Mode  # noqa: E402
from landmarks import CONNECTIONS  # noqa: E402
from simulatedHand import FIST, OPEN, PINCH, blend, place  # noqa: E402

W, H = 960, 480
FPS = 25
FRAME = (640, 480)
PALM = 95
CAM = (24, 60, 400, 300)        # x, y, width, height of the two panels
DESK = (448, 60, 488, 300)

BG, PANEL, LINE = (.055, .065, .085), (.09, .105, .135), (.2, .23, .29)
TEXT, DIM = (.93, .94, .96), (.55, .59, .66)
AMBER, CORAL, TEAL = (1, .72, .3), (1, .47, .42), (.35, .8, .72)

# (seconds, cursor target in 0..1 of the desktop, pose)
FILE, FOLDER, BUTTON = (.16, .30), (.86, .34), (.555, .70)
SCRIPT = [
    (0.0, (.40, .50), OPEN), (0.5, (.40, .50), OPEN),
    (1.3, BUTTON, OPEN), (1.6, BUTTON, OPEN),
    (1.75, BUTTON, PINCH), (1.9, BUTTON, PINCH), (2.05, BUTTON, OPEN), (2.7, BUTTON, OPEN),
    (3.5, FILE, OPEN), (3.8, FILE, OPEN),
    (3.95, FILE, PINCH), (4.4, FILE, PINCH), (5.5, FOLDER, PINCH), (5.8, FOLDER, PINCH),
    (5.95, FOLDER, OPEN), (6.5, FOLDER, OPEN),
    (7.1, (.35, .50), OPEN), (7.4, (.35, .50), FIST), (7.7, (.35, .50), FIST),
    (8.1, (.75, .50), FIST), (8.6, (.75, .50), FIST), (8.9, (.75, .50), OPEN),
    (9.4, (.50, .30), OPEN), (9.7, (.50, .30), FIST), (10.0, (.50, .30), FIST),
    (10.4, (.50, .80), FIST), (11.0, (.50, .80), FIST), (11.3, (.50, .80), OPEN),
    (12.2, (.40, .50), OPEN),
]
LEGEND = [
    ("Point", "move the cursor", (Mode.POINT,)),
    ("Pinch", "click", (Mode.PINCH,)),
    ("Hold the pinch", "drag", (Mode.DRAG,)),
    ("Fist and pull", "switch windows", (Mode.FIST,)),
]


def handAt(t, rng):
    for (t0, p0, a), (t1, p1, b) in zip(SCRIPT, SCRIPT[1:]):
        if t <= t1:
            break
    s = min(1, max(0, (t - t0) / (t1 - t0)))
    s = s * s * (3 - 2 * s)
    target = [u + (v - u) * s for u, v in zip(p0, p1)]
    m = config.ACTIVE_MARGIN
    # Put the wrist where an open hand's fingertip would land on the target.
    wrist = [(m + (1 - 2 * m) * v) * size - PALM * tip
             for v, size, tip in zip(target, FRAME, OPEN[8])]
    hand = place(blend(a, b, s), wrist, PALM)
    return [(x + rng.gauss(0, .5), y + rng.gauss(0, .5)) for x, y in hand]


class Desktop:
    """A pretend desktop. It knows only what the engine reports."""

    def __init__(self):
        self.cursor = (.4, .5)
        self.file, self.dragging, self.stored = FILE, False, False
        self.front, self.hidden = 0, False
        self.slide = [0.0, 0.0]     # window swap, minimise (animated 0..1)
        self.click_time, self.saved = -9, False
        self.label, self.label_time = "", -9

    def apply(self, result, t):
        if result.cursor:
            self.cursor = result.cursor
        act = result.action
        if act:
            self.label_time = t
            self.label = {Action.CLICK: "Click", Action.GRAB: "Mouse down",
                          Action.DROP: "Mouse up", Action.PULL_RIGHT: "Alt + Tab",
                          Action.PULL_LEFT: "Win + Tab"}.get(act, "Win + D")
        if act is Action.CLICK:
            self.click_time = t
            self.saved |= math.dist(self.cursor, BUTTON) < .08
        elif act is Action.GRAB:
            self.dragging = math.dist(self.cursor, self.file) < .08
        elif act is Action.DROP:
            self.stored = self.dragging and math.dist(self.cursor, FOLDER) < .1
            self.dragging = False
        elif act is Action.PULL_RIGHT:
            self.front = 1 - self.front
        elif act in (Action.PULL_UP, Action.PULL_DOWN):
            self.hidden = not self.hidden
        if self.dragging:
            self.file = self.cursor
        for i, goal in enumerate((self.front, self.hidden)):
            self.slide[i] += (goal - self.slide[i]) * .28


def rounded(c, x, y, w, h, r):
    c.new_sub_path()
    for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                      (x + r, y + h - r, 90), (x + r, y + r, 180)):
        c.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
    c.close_path()


def box(c, rect, r, fill, stroke=None, width=1):
    rounded(c, *rect, r)
    c.set_source_rgba(*fill)
    c.fill_preserve() if stroke else c.fill()
    if stroke:
        c.set_source_rgba(*stroke)
        c.set_line_width(width)
        c.stroke()


def text(c, x, y, s, size, color, bold=False, center=False):
    c.select_font_face("Inter", cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    if center:
        x -= c.text_extents(s)[4] / 2
    c.move_to(x, y)
    c.set_source_rgba(*color)
    c.show_text(s)


def drawCamera(c, hand, engine):
    x, y, w, h = CAM
    color = {Mode.PINCH: AMBER, Mode.DRAG: AMBER, Mode.FIST: CORAL}.get(engine.mode, TEXT)
    box(c, CAM, 10, PANEL, LINE)
    c.save()
    rounded(c, *CAM, 10)
    c.clip()
    k = w / FRAME[0]
    m = config.ACTIVE_MARGIN
    c.set_dash([4, 5])
    c.rectangle(x + m * w, y + m * h, (1 - 2 * m) * w, (1 - 2 * m) * h)
    c.set_source_rgb(*LINE)
    c.set_line_width(1.2)
    c.stroke()
    c.set_dash([])
    pts = [(x + px * k, y + py * k) for px, py in hand]
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgb(*color)
    c.set_line_width(3)
    for a, b in CONNECTIONS:
        c.move_to(*pts[a])
        c.line_to(*pts[b])
    c.stroke()
    for i, p in enumerate(pts):
        c.arc(*p, 5 if i == 8 else 3.6, 0, 7)
        c.set_source_rgb(*(TEAL if i == 8 else PANEL))
        c.fill_preserve()
        c.set_source_rgb(*color)
        c.set_line_width(1.6)
        c.stroke()
    if engine.mode is Mode.FIST:
        sx, sy = x + engine.grab_point[0] * k, y + engine.grab_point[1] * k
        ex, ey = pts[0]
        d = math.dist((sx, sy), (ex, ey))
        if d > 8:
            ang = math.atan2(ey - sy, ex - sx)
            c.set_source_rgb(*AMBER)
            c.set_line_width(3)
            c.move_to(sx, sy)
            c.line_to(ex, ey)
            for side in (2.6, -2.6):
                c.move_to(ex, ey)
                c.line_to(ex + 11 * math.cos(ang + side), ey + 11 * math.sin(ang + side))
            c.stroke()
    c.restore()


def drawWindow(c, x, y, w, h, title, front):
    box(c, (x, y, w, h), 8, (.135, .155, .195), AMBER if front else LINE, 1.4)
    text(c, x + 14, y + 22, title, 12, TEXT if front else DIM, bold=True)
    c.move_to(x, y + 33)
    c.line_to(x + w, y + 33)
    c.set_source_rgb(*LINE)
    c.set_line_width(1)
    c.stroke()


def drawDesktop(c, d, t):
    x, y, w, h = DESK
    box(c, DESK, 10, PANEL, LINE)
    c.save()
    rounded(c, *DESK, 10)
    c.clip()

    fx, fy = x + FOLDER[0] * w, y + FOLDER[1] * h
    near = d.dragging and math.dist(d.file, FOLDER) < .1
    c.rectangle(fx - 24, fy - 23, 20, 8)
    c.set_source_rgb(*(TEXT if near else TEAL))
    c.fill()
    box(c, (fx - 24, fy - 18, 48, 34), 4, TEXT if near else TEAL)
    text(c, fx, fy + 32, "1 file" if d.stored else "Folder", 11, DIM, center=True)

    swap, down = d.slide
    drop = down * h
    wins = [("Editor", x + 130, y + 62), ("Browser", x + 160, y + 88)]
    front = 1 if swap > .5 else 0
    for i in (1 - front, front):
        name, wx, wy = wins[i]
        wy += drop
        drawWindow(c, wx, wy, 206, 166, name, i == front)
        for n, length in enumerate((150, 120, 138) if i == 0 else (90, 164, 164)):
            box(c, (wx + 14, wy + 46 + n * 14, length, 5), 2.5, LINE)
        if i == 0:
            bx, by = x + BUTTON[0] * w - 38, y + BUTTON[1] * h - 14 + drop
            pressed = t - d.click_time < .25
            box(c, (bx, by, 76, 28), 6, TEAL if d.saved else (AMBER if pressed else LINE))
            text(c, bx + 38, by + 18.5, "Saved" if d.saved else "Save", 12,
                 BG if d.saved else TEXT, bold=True, center=True)

    if not d.stored:
        px, py = x + d.file[0] * w, y + d.file[1] * h
        box(c, (px - 15, py - 19, 30, 38), 4, AMBER if d.dragging else TEXT)
        for n in range(3):
            c.rectangle(px - 9, py - 8 + n * 7, 18, 2)
        c.set_source_rgb(*BG)
        c.fill()
        if not d.dragging:
            text(c, px, py + 34, "notes.txt", 11, DIM, center=True)

    mx, my = x + d.cursor[0] * w, y + d.cursor[1] * h
    age = t - d.click_time
    if age < .45:
        c.arc(mx, my, 6 + age * 60, 0, 7)
        c.set_source_rgba(*AMBER, 1 - age / .45)
        c.set_line_width(2.5)
        c.stroke()
    for n, (px, py) in enumerate(((0, 0), (0, 17), (4.2, 13.4), (7, 19.5), (10, 18.2),
                                  (7.2, 12.2), (12.6, 12))):
        (c.line_to if n else c.move_to)(mx + px, my + py)
    c.close_path()
    c.set_source_rgb(1, 1, 1)
    c.fill_preserve()
    c.set_source_rgb(*BG)
    c.set_line_width(1.3)
    c.stroke()

    if t - d.label_time < 1.0:
        box(c, (x + w / 2 - 62, y + h - 42, 124, 28), 14, AMBER)
        text(c, x + w / 2, y + h - 23, d.label, 13, BG, bold=True, center=True)
    c.restore()


def drawLegend(c, mode):
    w = (W - 48 - 3 * 12) / 4
    for i, (name, effect, modes) in enumerate(LEGEND):
        on = mode in modes
        x = 24 + i * (w + 12)
        box(c, (x, 384, w, 62), 10, (.16, .15, .12) if on else PANEL, AMBER if on else LINE, 1.4)
        text(c, x + 16, 411, name, 15, TEXT if on else DIM, bold=True)
        text(c, x + 16, 431, effect, 13, AMBER if on else DIM)


def main():
    out = ROOT / "assets" / "demo.gif"
    out.parent.mkdir(exist_ok=True)
    ffmpeg = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf",
         "split[a][b];[a]palettegen=max_colors=64:stats_mode=full[p];"
         "[b][p]paletteuse=dither=none:diff_mode=rectangle", str(out)],
        stdin=subprocess.PIPE)
    engine, desktop, rng = GestureEngine(), Desktop(), random.Random(7)

    for n in range(int(SCRIPT[-1][0] * FPS)):
        t = n / FPS
        hand = handAt(t, rng)
        result = engine.update(hand, FRAME, t)
        desktop.apply(result, t)
        if result.action:
            print(f"{t:5.2f}s  {result.action.name}")

        surface = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        c = cairo.Context(surface)
        c.set_source_rgb(*BG)
        c.paint()
        text(c, CAM[0], 42, "Hand landmarks", 14, TEXT, bold=True)
        text(c, CAM[0] + 122, 42, "simulated input, real gesture engine", 12, DIM)
        text(c, DESK[0], 42, "Desktop", 14, TEXT, bold=True)
        drawCamera(c, hand, engine)
        drawDesktop(c, desktop, t)
        drawLegend(c, engine.mode)
        surface.flush()
        ffmpeg.stdin.write(bytes(surface.get_data()))

    ffmpeg.stdin.close()
    sys.exit(ffmpeg.wait())


if __name__ == "__main__":
    main()
