import cv2
import numpy as np

# The Backend refuses a snapshot larger than 1 MiB (docs/api/backend-v1.md).
MAX_SNAPSHOT_BYTES = 1024 * 1024
_QUALITIES = (85, 70, 50, 30)


def encode_snapshot(
    frame: np.ndarray,
    max_bytes: int = MAX_SNAPSHOT_BYTES,
    qualities: tuple[int, ...] = _QUALITIES,
) -> bytes | None:
    """JPEG of the frame that fits `max_bytes`, trying lower quality step by step. None if nothing fits."""
    for quality in qualities:
        ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
        if ok and encoded.size <= max_bytes:
            return encoded.tobytes()
    return None
