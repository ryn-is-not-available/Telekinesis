# ✋ Telekinesis

**Control your PC without touching it.** Telekinesis tracks your hand through a webcam and turns it into a mouse and a window switcher, in real time.

## Gestures

| Gesture | Action |
|---|---|
| ☝️ Move your **index finger** | Moves the cursor (smoothed so it doesn't jitter) |
| 🤏 Touch **thumb and middle finger** | Left click |
| ✊ Make a **fist** and pull **right** | Switch to the next window (`Alt + Tab`) |
| ✊ Make a **fist** and pull **left** | Open Task View (`Win + Tab`) |
| ✊ Make a **fist** and pull **down / up** | Show the desktop (`Win + D`) |

Cursor and click control pause while your hand is in a fist, so grabbing never sends stray clicks. A short cooldown stops one pull from firing twice.

## How it works

```mermaid
flowchart LR
    CAM["Webcam<br/>640×480 @ 30 fps"] --> MP["MediaPipe<br/>21 hand landmarks"]
    MP --> G{"Fist?"}
    G -- no --> M["Map index tip → screen<br/>exponential smoothing"] --> OS["PyAutoGUI<br/>move · click"]
    G -- yes --> P["Track wrist delta<br/>> 40 px → hotkey"] --> OS
```

- **`handTracker.py`** runs MediaPipe hand-landmark detection on each frame.
- **`mapping.py`** maps the central part of the camera frame to the full screen, so you don't have to reach the edges of the frame.
- **`gestureController.py`** handles smoothing, pinch-to-click (with debounce), fist detection (all four fingertips curled below their middle joints) and the pull gestures.
- **`config.py`** holds every tunable value.

## Run it

> Requires Python 3.10+ and a webcam. The window-switching hotkeys target **Windows**.

```bash
git clone https://github.com/ryn-is-not-available/Telekinesis.git
cd Telekinesis
pip install -r requirements.txt
python main.py
```

A preview window opens and shows whether it sees `OPEN` or `FIST`. Press **`q`** to quit.

## Tuning (`config.py`)

| Setting | Default | What it does |
|---|---|---|
| `SMOOTHING_FACTOR` | `0.5` | Lower is smoother but slower; higher is snappier |
| `PULL_THRESHOLD` | `40` px | How far a fist must travel to trigger an action |
| `COOLDOWN` | `0.8` s | Minimum time between two pull actions |
| `CAMERA_WIDTH` / `CAMERA_HEIGHT` | `640` / `480` | Capture resolution |

## Stack

`Python` · `OpenCV` · `MediaPipe` · `PyAutoGUI`
