"""Turns hand landmarks into gestures.

This module never touches the camera, the mouse or the clock: landmarks and a
timestamp go in, a Result comes out. That is what makes every gesture testable
without a webcam.
"""
import math
from dataclasses import dataclass
from enum import Enum, auto

import config
from landmarks import Landmark
from mapping import toActiveRegion
from smoothing import OneEuroFilter


class Mode(Enum):
    NO_HAND = auto()
    POINT = auto()
    PINCH = auto()
    DRAG = auto()
    FIST = auto()


class Action(Enum):
    CLICK = auto()
    GRAB = auto()
    DROP = auto()
    PULL_LEFT = auto()
    PULL_RIGHT = auto()
    PULL_UP = auto()
    PULL_DOWN = auto()


@dataclass(frozen=True)
class Result:
    mode: Mode
    cursor: tuple | None = None    # (x, y) in 0..1, or None to leave it alone
    action: Action | None = None


INDEX = (Landmark.INDEX_TIP, Landmark.INDEX_PIP)
MIDDLE = (Landmark.MIDDLE_TIP, Landmark.MIDDLE_PIP)
RING = (Landmark.RING_TIP, Landmark.RING_PIP)
PINKY = (Landmark.PINKY_TIP, Landmark.PINKY_PIP)
FINGERS = (INDEX, MIDDLE, RING, PINKY)


def palmSize(hand):
    """Size of the hand in pixels, whichever way it is turned.

    Palm length shrinks when the hand tilts towards the camera, so palm width
    (about 0.8 of the length) serves as a lower bound.
    """
    length = math.dist(hand[Landmark.WRIST], hand[Landmark.MIDDLE_MCP])
    width = math.dist(hand[Landmark.INDEX_MCP], hand[Landmark.PINKY_MCP])
    return max(length, width * 1.2)


def isCurled(hand, finger):
    """True if the fingertip is closer to the wrist than the finger's middle joint.

    Measuring from the wrist, not by height in the image, makes this work at any
    hand rotation.
    """
    tip, pip = finger
    wrist = hand[Landmark.WRIST]
    return math.dist(hand[tip], wrist) < math.dist(hand[pip], wrist)


def isFist(hand):
    return all(isCurled(hand, finger) for finger in FINGERS)


class GestureEngine:
    def __init__(self):
        self.filter_x = OneEuroFilter(config.SMOOTHING_MIN_CUTOFF, config.SMOOTHING_BETA)
        self.filter_y = OneEuroFilter(config.SMOOTHING_MIN_CUTOFF, config.SMOOTHING_BETA)
        self.last_pull = -math.inf
        self.last_seen = -math.inf
        self._reset()

    def _reset(self):
        self.mode = Mode.NO_HAND
        self.fist_since = None
        self.grab_point = None      # wrist position when the fist closed
        self.grab_palm = None
        self.pull_done = False
        self.pinch_armed = False    # a pinch only counts after an open hand
        self.pinch_since = None
        self.pinch_cursor = None
        self.filter_x.reset()
        self.filter_y.reset()

    def update(self, hand, frame_size, now):
        """hand: 21 (x, y) points in pixels, or None. now: seconds, increasing."""
        if hand is None or palmSize(hand) < 1:
            if now - self.last_seen <= config.LOST_GRACE:
                return Result(self.mode)
            return self.release()
        self.last_seen = now

        if isFist(hand):
            if self.fist_since is None:
                self.fist_since = now
            if now - self.fist_since < config.FIST_HOLD:
                return Result(self.mode)    # not sure yet: hold everything still
            return self._fist(hand, now)

        self.fist_since = None
        if self.mode is Mode.FIST:
            self._reset()
        return self._pointer(hand, frame_size, now)

    def release(self):
        """Forget the hand, letting go of the mouse button if it was held."""
        action = Action.DROP if self.mode is Mode.DRAG else None
        self._reset()
        return Result(self.mode, action=action)

    def _fist(self, hand, now):
        wrist = hand[Landmark.WRIST]
        if self.mode is not Mode.FIST:
            action = Action.DROP if self.mode is Mode.DRAG else None
            self.mode = Mode.FIST
            self.grab_point, self.grab_palm = wrist, palmSize(hand)
            self.pull_done = False
            return Result(self.mode, action=action)

        # One pull per grab: open the hand to arm the next one.
        if self.pull_done or now - self.last_pull < config.COOLDOWN:
            return Result(self.mode)

        dx = (wrist[0] - self.grab_point[0]) / self.grab_palm
        dy = (wrist[1] - self.grab_point[1]) / self.grab_palm
        if max(abs(dx), abs(dy)) < config.PULL_THRESHOLD:
            return Result(self.mode)

        self.pull_done = True
        self.last_pull = now
        if abs(dx) >= abs(dy):
            action = Action.PULL_RIGHT if dx > 0 else Action.PULL_LEFT
        else:
            action = Action.PULL_DOWN if dy > 0 else Action.PULL_UP
        return Result(self.mode, action=action)

    def _pointer(self, hand, frame_size, now):
        tip = hand[Landmark.INDEX_TIP]
        cursor = (
            self.filter_x(toActiveRegion(tip[0] / frame_size[0], config.ACTIVE_MARGIN), now),
            self.filter_y(toActiveRegion(tip[1] / frame_size[1], config.ACTIVE_MARGIN), now),
        )
        gap = math.dist(hand[Landmark.THUMB_TIP], hand[Landmark.MIDDLE_TIP]) / palmSize(hand)

        if self.mode in (Mode.PINCH, Mode.DRAG):
            if gap > config.PINCH_OPEN:
                action = Action.DROP if self.mode is Mode.DRAG else Action.CLICK
                self.mode = Mode.POINT
                return Result(self.mode, action=action)
            if self.mode is Mode.DRAG:
                return Result(self.mode, cursor)
            held = now - self.pinch_since >= config.DRAG_HOLD
            moved = math.dist(cursor, self.pinch_cursor) > config.DRAG_MOVE
            if held or moved:
                self.mode = Mode.DRAG
                return Result(self.mode, action=Action.GRAB)
            return Result(self.mode)        # cursor frozen, so clicks land where aimed

        if isCurled(hand, RING):
            # Pointing with the other fingers folded rests the thumb on the
            # middle finger. That is not a pinch.
            self.pinch_armed = False
        elif gap > config.PINCH_OPEN:
            self.pinch_armed = True
        elif gap < config.PINCH_CLOSE and self.pinch_armed:
            self.mode = Mode.PINCH
            self.pinch_since, self.pinch_cursor = now, cursor
            return Result(self.mode)
        self.mode = Mode.POINT
        return Result(self.mode, cursor)
