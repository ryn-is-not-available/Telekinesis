import threading

import cv2

import config


class CameraError(RuntimeError):
    pass


class VideoStream:
    """Reads the camera on its own thread, so a slow frame never builds up lag."""

    def __init__(self, src=0):
        self.cap = cv2.VideoCapture(src)
        if not self.cap.isOpened():
            self.cap.release()
            raise CameraError(f"Could not open camera {src}. Is it plugged in, "
                              "or in use by another app?")
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
        self.cap.set(cv2.CAP_PROP_FPS, config.FRAME_RATE)

        self.frame = None
        self.running = True
        self.ready = threading.Condition()
        self.thread = threading.Thread(target=self._update, daemon=True)
        self.thread.start()

    def _update(self):
        while self.running:
            ok, frame = self.cap.read()
            with self.ready:
                if ok:
                    self.frame = frame
                else:
                    self.running = False
                self.ready.notify()

    def read(self, timeout=5.0):
        """Waits for a frame that has not been returned yet."""
        with self.ready:
            self.ready.wait_for(lambda: self.frame is not None or not self.running, timeout)
            if self.frame is None:
                raise CameraError("The camera stopped sending frames.")
            frame, self.frame = self.frame, None
            return frame

    def release(self):
        self.running = False
        self.thread.join(timeout=2)
        self.cap.release()
