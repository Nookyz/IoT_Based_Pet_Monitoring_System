import os
from typing import Protocol

import cv2
import numpy as np


class SourceError(Exception):
    """A stream could not be opened."""


class VideoSource(Protocol):
    def read(self) -> np.ndarray | None:
        """The next frame, or None when the stream ended or stalled."""
        ...

    def close(self) -> None: ...


class _CaptureSource:
    def __init__(self, capture: cv2.VideoCapture) -> None:
        self._capture = capture

    def read(self) -> np.ndarray | None:
        ok, frame = self._capture.read()
        return frame if ok else None

    def close(self) -> None:
        self._capture.release()


def open_source(url: str, timeout_seconds: float) -> VideoSource:
    """Open an RTSP stream (or any file or URL OpenCV can read). Opening and every read give up after the timeout."""
    # RTSP over TCP survives Docker networks and Wi-Fi better than UDP. Read when a stream is opened.
    os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp")
    timeout_ms = int(timeout_seconds * 1000)
    capture = cv2.VideoCapture(
        url,
        cv2.CAP_FFMPEG,
        [
            cv2.CAP_PROP_OPEN_TIMEOUT_MSEC,
            timeout_ms,
            cv2.CAP_PROP_READ_TIMEOUT_MSEC,
            timeout_ms,
        ],
    )
    if not capture.isOpened():
        capture.release()
        raise SourceError("could not open the stream")
    return _CaptureSource(capture)
