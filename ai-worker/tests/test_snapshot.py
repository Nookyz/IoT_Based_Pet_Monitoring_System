import cv2
import numpy as np

from app.snapshot import MAX_SNAPSHOT_BYTES, encode_snapshot


def noisy_frame() -> np.ndarray:
    return np.random.default_rng(1).integers(0, 256, size=(480, 640, 3), dtype=np.uint8)


def test_a_normal_frame_becomes_a_jpeg() -> None:
    frame = np.full((480, 640, 3), 90, dtype=np.uint8)

    jpeg = encode_snapshot(frame)

    assert jpeg is not None
    assert jpeg.startswith(b"\xff\xd8\xff")
    assert len(jpeg) <= MAX_SNAPSHOT_BYTES
    decoded = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
    assert decoded.shape == frame.shape


def test_lower_quality_is_used_when_the_first_try_is_too_big() -> None:
    frame = noisy_frame()
    best = encode_snapshot(frame, max_bytes=10**9, qualities=(85,))
    worst = encode_snapshot(frame, max_bytes=10**9, qualities=(30,))
    assert best is not None and worst is not None
    limit = (len(best) + len(worst)) // 2

    jpeg = encode_snapshot(frame, max_bytes=limit)

    assert jpeg is not None
    assert len(jpeg) <= limit


def test_none_is_returned_when_nothing_fits() -> None:
    assert encode_snapshot(noisy_frame(), max_bytes=10) is None
