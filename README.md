# Telekinesis

[![tests](https://github.com/ryn-is-not-available/Telekinesis/actions/workflows/tests.yml/badge.svg)](https://github.com/ryn-is-not-available/Telekinesis/actions/workflows/tests.yml)

Control your PC with your hand and an ordinary webcam: point, click, drag and switch windows without touching anything.

![A hand pointing, clicking, dragging a file and switching windows](assets/demo.gif)

*The hand in this animation is simulated. Its landmarks go through the same gesture engine as the webcam's, and the desktop only reacts to what the engine reports ([source](scripts/render_demo.py)).*

## Gestures

| Gesture | Action |
|---|---|
| Move your index finger | Move the cursor |
| Tap thumb and middle finger together | Left click |
| Keep them together | Drag; open to drop |
| Make a fist, pull right | Alt + Tab |
| Make a fist, pull left | Task View (Win + Tab) |
| Make a fist, pull up or down | Show the desktop (Win + D) |

## Run it

You need Python 3.10+ and a webcam. The window shortcuts are for Windows.

```bash
git clone https://github.com/ryn-is-not-available/Telekinesis.git
cd Telekinesis
pip install -r requirements.txt
python main.py --dry-run   # see the gestures without giving up your mouse
python main.py             # take control
```

Press `q` in the preview window to quit, or push the real mouse into a corner of the screen for an emergency stop. Use `--camera 1` to pick another webcam.

## How it works

```mermaid
flowchart LR
    A[videoStream<br/>camera thread] -->|latest frame| B[handTracker<br/>MediaPipe]
    B -->|21 landmarks| C[gestureEngine<br/>pure logic]
    C -->|cursor + action| D[gestureController<br/>mouse and keyboard]
    C --> E[overlay<br/>preview window]
```

The gesture engine never touches the camera, the mouse or the clock. Landmarks and a timestamp go in, a result comes out. So every gesture can be tested without a webcam, and the same code drives the animation above.

## Problems worth solving

**A steady cursor that doesn't lag.** Averaging frames forces a choice between the two. The cursor uses a [One Euro filter](https://gery.casiez.net/1euro/), which smooths hard when the hand is still and lets go when it moves. Compared with the exponential smoothing it replaced, on simulated 30 fps input:

| | Exponential (0.5) | One Euro |
|---|---|---|
| Jitter, hand still (1920 px screen) | 4.3 px | **2.5 px** |
| Lag, slow move (0.2 screens/s) | **33 ms** | 43 ms |
| Lag, fast move (2 screens/s) | 33 ms | **10 ms** |

**Working at any distance and angle.** A fixed pixel threshold breaks as soon as you lean back. Distances are measured in palm sizes, and a finger counts as curled when its tip is closer to the wrist than its middle joint, which holds however the hand is turned.

**Not clicking by accident.** Closing a fist brings the thumb and middle finger together, and so does pointing with the other fingers folded. A pinch only counts if it starts from an open hand with the ring finger up. The cursor freezes while you pinch, so the click lands where you aimed.

**One pull, one action.** Win + D sent twice undoes itself. Each grab fires once, and you open your hand to arm the next.

**Failing safely.** Losing sight of the hand mid-drag releases the mouse button. Gaps under 0.2 s are ignored, so a single missed frame doesn't drop what you're holding.

**Keeping up with the camera.** Frames are read on a separate thread and only the newest is processed. MediaPipe's video mode follows the hand between frames instead of searching for it each time, which cut detection from about 23 ms to 12 ms per frame on a 2-core CPU.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

They play scripted hand movements through the engine at 30 fps and check what it does.

## Tuning

Every threshold is in [`config.py`](config.py), with its unit and effect. Start with `SMOOTHING_MIN_CUTOFF` if the cursor shakes, and `PULL_THRESHOLD` if pulls fire too easily.

## Limits

- One hand, one monitor, left click only.
- Alt + Tab swaps between the two most recent windows; it doesn't cycle through all of them.
- Poor light or a hand edge-on to the camera makes the landmarks less reliable.
