from pathlib import Path

import cv2
import numpy as np
import pytest

from app.frame_source import SourceError, open_source


def write_video(path: Path, frames: int) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10, (64, 48))
    for index in range(frames):
        writer.write(np.full((48, 64, 3), 20 * index, dtype=np.uint8))
    writer.release()


def test_frames_are_read_until_the_stream_ends(tmp_path: Path) -> None:
    path = tmp_path / "clip.avi"
    write_video(path, frames=5)

    source = open_source(str(path), timeout_seconds=5)
    frames = [source.read() for _ in range(6)]
    source.close()

    assert all(frame is not None and frame.shape == (48, 64, 3) for frame in frames[:5])
    assert frames[5] is None


def test_a_missing_stream_raises_source_error(tmp_path: Path) -> None:
    with pytest.raises(SourceError):
        open_source(str(tmp_path / "missing.avi"), timeout_seconds=1)
