import pyautogui as pg

import config
from gestureEngine import Action
from mapping import toScreen


class GestureController:
    """Carries out the engine's results with the real mouse and keyboard."""

    def __init__(self):
        pg.PAUSE = 0
        self.width, self.height = pg.size()
        self.button_down = False

    def apply(self, result):
        if result.cursor is not None:
            pg.moveTo(toScreen(result.cursor[0], self.width),
                      toScreen(result.cursor[1], self.height))

        if result.action is Action.CLICK:
            pg.click()
        elif result.action is Action.GRAB:
            pg.mouseDown()
            self.button_down = True
        elif result.action is Action.DROP:
            self.release()
        elif result.action is not None:
            pg.hotkey(*config.HOTKEYS[result.action.name])

    def release(self):
        """Never leave the mouse button held, even after a fail-safe stop."""
        if self.button_down:
            pg.FAILSAFE = False
            pg.mouseUp()
            pg.FAILSAFE = True
            self.button_down = False
