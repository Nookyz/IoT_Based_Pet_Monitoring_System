import logging
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Protocol

import numpy as np

from app.backoff import Backoff
from app.config import DetectorConfig, WorkerConfig
from app.cooldown import Cooldown
from app.detector import MotionDetector
from app.frame_source import SourceError, VideoSource, open_source
from app.models import CameraInfo, MotionEvent
from app.preprocess import prepare
from app.snapshot import encode_snapshot

logger = logging.getLogger(__name__)


class EventSink(Protocol):
    def submit(self, event: MotionEvent) -> bool: ...


def _utc_now() -> datetime:
    return datetime.now(UTC)


class CameraProcessor:
    """Detector, cooldown and event creation for one camera. Time is passed in, so tests do not have to wait."""

    def __init__(
        self,
        camera_id: str,
        detector_config: DetectorConfig,
        cooldown: Cooldown,
        submit: Callable[[MotionEvent], bool],
    ) -> None:
        self._camera_id = camera_id
        self._config = detector_config
        self._cooldown = cooldown
        self._submit = submit
        self._detector = MotionDetector(detector_config)

    def reset(self) -> None:
        """Forget the background, for a new connection. The cooldown is kept on purpose."""
        self._detector = MotionDetector(self._config)

    def handle(self, frame: np.ndarray, now: float, occurred_at: datetime) -> None:
        result = self._detector.update(
            prepare(frame, self._config.width, self._config.blur_kernel)
        )
        if result.scene_changed:
            logger.info(
                "Camera %s: the whole picture changed (%.0f%%), relearning",
                self._camera_id,
                result.changed_percent,
            )
        if not result.started:
            return
        if not self._cooldown.allow(now):
            logger.debug(
                "Camera %s: motion during the cooldown, no event", self._camera_id
            )
            return
        snapshot = encode_snapshot(frame)
        if snapshot is None:
            logger.warning(
                "Camera %s: no snapshot fits the size limit, sending the event without it",
                self._camera_id,
            )
        logger.info(
            "Camera %s: motion (%.1f%% of the picture changed)",
            self._camera_id,
            result.changed_percent,
        )
        self._submit(MotionEvent(self._camera_id, occurred_at, snapshot))


class CameraWorker(threading.Thread):
    """Reads the stream of one camera and reports motion. Reconnects with a growing delay when the stream is gone."""

    def __init__(
        self,
        camera: CameraInfo,
        config: WorkerConfig,
        detector_config: DetectorConfig,
        sender: EventSink,
        *,
        source_factory: Callable[[str, float], VideoSource] = open_source,
        clock: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        super().__init__(name=f"camera-{camera.id}", daemon=True)
        self.camera = camera
        self._config = config
        self._source_factory = source_factory
        self._clock = clock
        self._wall_clock = wall_clock
        self._stop_event = threading.Event()
        cooldown = Cooldown(config.event_cooldown_seconds)
        self._processor = CameraProcessor(
            camera.id, detector_config, cooldown, sender.submit
        )

    def stop(self) -> None:
        """Ask the worker to finish. It may take up to the stream timeout if it is waiting for a frame."""
        self._stop_event.set()

    def run(self) -> None:
        backoff = Backoff(
            self._config.reconnect_min_seconds, self._config.reconnect_max_seconds
        )
        # Only the first failure of a series is a warning, the retries after it would just repeat it.
        failing = False
        while not self._stop_event.is_set():
            try:
                source = self._source_factory(
                    self.camera.rtsp_url, self._config.stream_timeout_seconds
                )
            except SourceError as exc:
                if failing:
                    logger.debug("Camera %s: still no stream (%s)", self.camera.id, exc)
                else:
                    logger.warning(
                        "Camera %s: no stream (%s), will keep trying",
                        self.camera.id,
                        exc,
                    )
                    failing = True
                self._stop_event.wait(backoff.next())
                continue
            logger.info("Camera %s: stream opened", self.camera.id)
            failing = False
            self._processor.reset()
            try:
                self._read_loop(source, backoff)
            finally:
                source.close()
            if not self._stop_event.is_set():
                logger.warning("Camera %s: stream lost, reconnecting", self.camera.id)
                failing = True
                self._stop_event.wait(backoff.next())

    def _read_loop(self, source: VideoSource, backoff: Backoff) -> None:
        interval = 1.0 / self._config.process_fps
        next_at = 0.0
        first = True
        while not self._stop_event.is_set():
            frame = source.read()
            if frame is None:
                return
            if first:
                backoff.reset()
                first = False
            now = self._clock()
            # Frames between two processing moments are read and dropped, so no queue builds up.
            if now < next_at:
                continue
            next_at = now + interval
            try:
                self._processor.handle(frame, now, self._wall_clock())
            except Exception:
                logger.exception(
                    "Camera %s: processing failed, reconnecting", self.camera.id
                )
                return
