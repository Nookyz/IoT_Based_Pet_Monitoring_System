"""Motion detection against a slowly updated background.

Comparing with the previous frame misses slow objects: a pet that moves a few pixels per frame changes almost nothing
between two neighbours. Comparing with a background that adapts slowly keeps the whole displacement visible. The
price is that an object that stops moving fades into the background after a while. That is intended: the detector
reports motion, not presence.
"""

from dataclasses import dataclass

import numpy as np

from app.config import DetectorConfig


@dataclass(frozen=True)
class MotionResult:
    # Percent of pixels that differ from the background by more than the threshold.
    changed_percent: float
    # True from the moment motion is confirmed until it has been quiet for `release_frames` frames.
    active: bool
    # True only on the frame on which motion is confirmed. This is the moment to create an event.
    started: bool
    # True when almost the whole picture changed at once and the background was relearned instead.
    scene_changed: bool


class MotionDetector:
    """Feeds on prepared grayscale frames (see app.preprocess), one detector per camera."""

    def __init__(self, config: DetectorConfig) -> None:
        self._config = config
        self._background: np.ndarray | None = None
        self._moving = 0
        self._quiet = 0
        self._active = False

    def _reset(self, frame: np.ndarray) -> None:
        self._background = frame.astype(np.float32)
        self._moving = 0
        self._quiet = 0
        self._active = False

    def update(self, image: np.ndarray) -> MotionResult:
        """Compare one frame with the background and learn from it."""
        if image.ndim != 2:
            raise ValueError("expected a grayscale image")
        config = self._config
        frame = image.astype(np.float32)
        if self._background is None or self._background.shape != frame.shape:
            # The first frame, or the stream changed its size: nothing to compare with yet.
            self._reset(frame)
            return MotionResult(0.0, False, False, False)

        changed = np.abs(frame - self._background) > config.threshold
        changed_percent = 100.0 * float(np.count_nonzero(changed)) / changed.size
        if changed_percent > config.max_area_percent:
            self._reset(frame)
            return MotionResult(changed_percent, False, False, True)

        self._background += config.alpha * (frame - self._background)

        started = False
        if changed_percent >= config.min_area_percent:
            self._quiet = 0
            self._moving += 1
            if not self._active and self._moving >= config.confirm_frames:
                self._active = True
                started = True
        else:
            self._moving = 0
            if self._active:
                self._quiet += 1
                if self._quiet >= config.release_frames:
                    self._active = False
                    self._quiet = 0
        return MotionResult(changed_percent, self._active, started, False)
