"""Runs the controller against a fake PyAutoGUI, so no desktop is needed."""
import sys
from unittest.mock import MagicMock, call

import pytest

from gestureEngine import Action, Mode, Result


@pytest.fixture
def pg(monkeypatch):
    fake = MagicMock()
    fake.size.return_value = (1920, 1080)
    monkeypatch.setitem(sys.modules, "pyautogui", fake)
    monkeypatch.delitem(sys.modules, "gestureController", raising=False)
    return fake


@pytest.fixture
def controller(pg):
    from gestureController import GestureController
    return GestureController()


def test_cursor_stays_clear_of_the_failsafe_corners(pg, controller):
    controller.apply(Result(Mode.POINT, (0.0, 0.0)))
    controller.apply(Result(Mode.POINT, (1.0, 1.0)))
    assert pg.moveTo.call_args_list == [call(1, 1), call(1918, 1078)]


@pytest.mark.parametrize("action, keys", [
    (Action.PULL_RIGHT, ("alt", "tab")), (Action.PULL_LEFT, ("win", "tab")),
    (Action.PULL_DOWN, ("win", "d")), (Action.PULL_UP, ("win", "d")),
])
def test_pulls_send_hotkeys(pg, controller, action, keys):
    controller.apply(Result(Mode.FIST, action=action))
    pg.hotkey.assert_called_once_with(*keys)


def test_release_lets_go_of_a_held_button_once(pg, controller):
    controller.apply(Result(Mode.DRAG, action=Action.GRAB))
    controller.release()
    controller.release()
    pg.mouseUp.assert_called_once()
