import argparse
import sys
import time

import cv2

import overlay
from gestureEngine import GestureEngine
from handTracker import HandTracker
from videoStream import CameraError, VideoStream

WINDOW = "Telekinesis"


def parseArgs():
    parser = argparse.ArgumentParser(description="Control your PC with your hand.")
    parser.add_argument("--camera", type=int, default=0, help="camera index (default: 0)")
    parser.add_argument("--dry-run", action="store_true",
                        help="show the gestures without touching the mouse or keyboard")
    return parser.parse_args()


def run(stream, tracker, engine, controller):
    last_action, action_time = None, 0.0
    fps, previous = 0.0, time.monotonic()

    while True:
        img = cv2.flip(stream.read(), 1)    # mirror, so right is right
        now = time.monotonic()
        hand = tracker.findHand(img, now)
        result = engine.update(hand, (img.shape[1], img.shape[0]), now)
        if controller:
            controller.apply(result)

        if result.action:
            last_action, action_time = result.action, now
        elif now - action_time > 1.0:
            last_action = None
        fps += 0.1 * (1 / max(now - previous, 1e-3) - fps)
        previous = now

        overlay.draw(img, hand, engine, last_action, fps)
        cv2.imshow(WINDOW, img)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            return


def main():
    args = parseArgs()
    controller, failsafe = None, ()
    if not args.dry_run:
        import pyautogui  # imported late: it needs a real desktop

        from gestureController import GestureController
        controller, failsafe = GestureController(), pyautogui.FailSafeException

    stream = None
    try:
        stream = VideoStream(args.camera)
        with HandTracker() as tracker:
            run(stream, tracker, GestureEngine(), controller)
    except CameraError as error:
        sys.exit(str(error))
    except failsafe:
        print("Stopped: the mouse was pushed into a corner of the screen.")
    except KeyboardInterrupt:
        pass
    finally:
        if controller:
            controller.release()
        if stream:
            stream.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
