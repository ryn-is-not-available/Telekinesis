import math
import random

import pytest

import config
from gestureEngine import Action, GestureEngine, Mode, isFist
from simulatedHand import FIST, OPEN, PINCH, POINT, blend, place

FRAME = (640, 480)
DT = 1 / 30


class Player:
    """Feeds poses to an engine at 30 fps and records what it does."""

    def __init__(self, palm=80):
        self.engine, self.palm, self.now = GestureEngine(), palm, 10.0
        self.actions, self.cursors = [], []

    def show(self, pose, wrist=(320, 350), seconds=0.2, to=None):
        steps = max(1, round(seconds / DT))
        for i in range(1, steps + 1):
            end = to or wrist
            at = tuple(a + (b - a) * i / steps for a, b in zip(wrist, end))
            self._step(None if pose is None else place(pose, at, self.palm))
        return self

    def morph(self, a, b, seconds=0.2, wrist=(320, 350)):
        steps = round(seconds / DT)
        for i in range(1, steps + 1):
            self._step(place(blend(a, b, i / steps), wrist, self.palm))
        return self

    def _step(self, hand):
        result = self.engine.update(hand, FRAME, self.now)
        self.now += DT
        if result.action:
            self.actions.append(result.action)
        if result.cursor:
            self.cursors.append(result.cursor)


@pytest.mark.parametrize("angle", range(0, 360, 30))
def test_fist_is_recognised_at_any_rotation(angle):
    assert isFist(place(FIST, (320, 240), angle=angle))
    assert not isFist(place(OPEN, (320, 240), angle=angle))
    assert not isFist(place(PINCH, (320, 240), angle=angle))


@pytest.mark.parametrize("palm", [35, 80, 160])
def test_quick_pinch_clicks_once_at_any_distance(palm):
    p = Player(palm).show(OPEN).show(PINCH).show(OPEN)
    assert p.actions == [Action.CLICK]


def test_cursor_is_frozen_during_a_pinch():
    p = Player().show(OPEN)
    before = len(p.cursors)
    p.show(PINCH, seconds=0.2)
    assert len(p.cursors) == before


def test_held_pinch_drags_then_drops():
    p = Player().show(OPEN).show(PINCH, seconds=0.5)
    assert p.actions == [Action.GRAB]
    p.show(PINCH, (320, 350), 0.5, to=(400, 350)).show(OPEN, (400, 350))
    assert p.actions == [Action.GRAB, Action.DROP]


def test_moving_pinch_drags_without_waiting():
    p = Player().show(OPEN).show(PINCH, (320, 350), 0.2, to=(400, 350))
    assert p.actions == [Action.GRAB]


@pytest.mark.parametrize("move, action", [
    ((80, 0), Action.PULL_RIGHT), ((-80, 0), Action.PULL_LEFT),
    ((0, -80), Action.PULL_UP), ((0, 80), Action.PULL_DOWN),
])
def test_pull_directions(move, action):
    end = (320 + move[0], 350 + move[1])
    p = Player().show(OPEN).show(FIST).show(FIST, (320, 350), 0.4, to=end)
    assert p.actions == [action]


def test_one_long_pull_fires_once():
    p = Player().show(FIST, (100, 350)).show(FIST, (100, 350), 3.0, to=(540, 350))
    assert p.actions == [Action.PULL_RIGHT]


def test_opening_the_hand_arms_the_next_pull():
    p = Player()
    for _ in range(2):
        p.show(FIST).show(FIST, (320, 350), 0.4, to=(420, 350)).show(OPEN, seconds=1)
    assert p.actions == [Action.PULL_RIGHT] * 2


def test_two_pulls_inside_the_cooldown_fire_once():
    p = Player()
    for _ in range(2):
        p.show(FIST).show(FIST, (320, 350), 0.1, to=(420, 350)).show(OPEN, seconds=0.1)
    assert p.actions == [Action.PULL_RIGHT]


def test_fist_that_reappears_elsewhere_is_not_a_pull():
    p = Player().show(FIST).show(None, seconds=1).show(FIST, (520, 350), 0.5)
    assert p.actions == []


def test_opening_and_closing_the_fist_never_clicks():
    p = Player().show(OPEN).morph(OPEN, FIST).show(FIST).morph(FIST, OPEN).show(OPEN)
    assert p.actions == []


def test_pointing_with_only_the_index_never_clicks():
    p = Player().show(OPEN).morph(OPEN, POINT).show(POINT, seconds=1).morph(POINT, OPEN).show(OPEN)
    assert p.actions == []
    assert len(p.cursors) > 40      # and the cursor keeps following it


def test_a_single_misread_frame_is_not_a_fist():
    p = Player().show(OPEN).show(FIST, seconds=DT).show(OPEN)
    assert p.engine.mode is Mode.POINT
    assert p.actions == []


def test_short_tracking_gap_keeps_the_drag():
    p = Player().show(OPEN).show(PINCH, seconds=0.5).show(None, seconds=0.1).show(PINCH)
    assert p.actions == [Action.GRAB]


def test_losing_the_hand_lets_go_of_the_button():
    p = Player().show(OPEN).show(PINCH, seconds=0.5).show(None, seconds=1)
    assert p.actions == [Action.GRAB, Action.DROP]
    assert p.engine.mode is Mode.NO_HAND


def test_cursor_reaches_its_target():
    p = Player().show(OPEN, (300, 330)).show(OPEN, (354.4, 390.4), seconds=2)
    # That puts the fingertip in the exact centre of the frame.
    assert p.cursors[-1] == pytest.approx((0.5, 0.5), abs=0.002)


def test_smoothing_reduces_jitter():
    rng = random.Random(1)
    p, raw = Player(), []
    for _ in range(300):
        wrist = (354 + rng.gauss(0, 1), 390 + rng.gauss(0, 1))
        tip_x = place(OPEN, wrist)[8][0] / FRAME[0]
        raw.append((tip_x - config.ACTIVE_MARGIN) / (1 - 2 * config.ACTIVE_MARGIN))
        p.show(OPEN, wrist, DT)

    def spread(values):
        mean = sum(values) / len(values)
        return math.sqrt(sum((v - mean) ** 2 for v in values) / len(values))

    assert spread([x for x, _ in p.cursors[30:]]) < 0.5 * spread(raw[30:])
