import pytest

import videoStream


class FakeCapture:
    def __init__(self, frames, opened=True):
        self.frames, self.opened = iter(frames), opened

    def isOpened(self):
        return self.opened

    def read(self):
        frame = next(self.frames, None)
        return frame is not None, frame

    def set(self, *_):
        pass

    def release(self):
        pass


def test_missing_camera_gives_a_clear_error(monkeypatch):
    monkeypatch.setattr(videoStream.cv2, "VideoCapture", lambda _: FakeCapture([], opened=False))
    with pytest.raises(videoStream.CameraError, match="Could not open camera 3"):
        videoStream.VideoStream(3)


def test_unplugged_camera_stops_instead_of_hanging(monkeypatch):
    monkeypatch.setattr(videoStream.cv2, "VideoCapture", lambda _: FakeCapture(["frame"]))
    stream = videoStream.VideoStream()
    assert stream.read() == "frame"
    with pytest.raises(videoStream.CameraError, match="stopped sending"):
        stream.read()
    stream.release()
