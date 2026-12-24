import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

import numpy as np

from app.backoff import Backoff
from app.config import CatConfig, DetectorConfig, WorkerConfig
from app.cooldown import Cooldown
from app.detector import MotionDetector
from app.frame_source import SourceError, VideoSource, open_source
from app.models import CameraEvent, CameraInfo, EventType
from app.preprocess import prepare
from app.snapshot import encode_snapshot

logger = logging.getLogger(__name__)


class EventSink(Protocol):
    def submit(self, event: CameraEvent) -> bool: ...


class CatFinder(Protocol):
    def find(self, frame: np.ndarray) -> float | None: ...


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class _PendingMotion:
    """Confirmed motion that is not reported yet, because a cat may still be found."""

    frame: np.ndarray
    occurred_at: datetime
    deadline: float


class CameraProcessor:
    """Detectors, cooldowns and event creation for one camera. Time is passed in, so tests do not have to wait."""

    def __init__(
        self,
        camera_id: str,
        detector_config: DetectorConfig,
        cooldown_seconds: float,
        submit: Callable[[CameraEvent], bool],
        cat_finder: CatFinder | None = None,
        cat_config: CatConfig | None = None,
    ) -> None:
        cat_config = cat_config or CatConfig()
        self._camera_id = camera_id
        self._config = detector_config
        self._submit = submit
        self._detector = MotionDetector(detector_config)
        # A cat is reported even right after a motion event, but not the other way round.
        self._motion_cooldown = Cooldown(cooldown_seconds)
        self._cat_cooldown = Cooldown(cooldown_seconds)
        self._cat_finder = cat_finder
        self._look_pause = Cooldown(cat_config.check_seconds)
        self._wait_seconds = cat_config.wait_seconds if cat_finder is not None else 0.0
        self._pending: _PendingMotion | None = None

    def reset(self) -> None:
        """Forget the background, for a new connection. The cooldowns are kept on purpose."""
        self._detector = MotionDetector(self._config)

    def finish(self) -> None:
        """The stream ended: report motion that was still waiting for a cat."""
        pending, self._pending = self._pending, None
        if pending is not None:
            self._send("motion", pending.frame, pending.occurred_at)

    def handle(self, frame: np.ndarray, now: float, occurred_at: datetime) -> None:
        result = self._detector.update(prepare(frame, self._config.width, self._config.blur_kernel))
        if result.scene_changed:
            logger.info(
                "Camera %s: the whole picture changed (%.0f%%), relearning",
                self._camera_id,
                result.changed_percent,
            )
        if result.started:
            if self._motion_cooldown.allow(now):
                logger.info("Camera %s: motion (%.1f%% of the picture changed)", self._camera_id, result.changed_percent)
                self._pending = _PendingMotion(frame, occurred_at, now + self._wait_seconds)
            else:
                logger.debug("Camera %s: motion during the cooldown, no motion event", self._camera_id)
        if result.active and self._cat_cooldown.ready(now) and self._sees_cat(frame, now):
            self._pending = None
            self._motion_cooldown.start(now)
            self._cat_cooldown.start(now)
            self._send("cat", frame, occurred_at)
        elif self._pending is not None and (now >= self._pending.deadline or not result.active):
            self.finish()

    def _sees_cat(self, frame: np.ndarray, now: float) -> bool:
        if self._cat_finder is None or not self._look_pause.allow(now):
            return False
        try:
            score = self._cat_finder.find(frame)
        except Exception:
            # Motion events must keep working without the model.
            logger.exception("Camera %s: looking for a cat failed", self._camera_id)
            return False
        if score is None:
            return False
        logger.info("Camera %s: cat (score %.2f)", self._camera_id, score)
        return True

    def _send(self, event_type: EventType, frame: np.ndarray, occurred_at: datetime) -> None:
        snapshot = encode_snapshot(frame)
        if snapshot is None:
            logger.warning(
                "Camera %s: no snapshot fits the size limit, sending the event without it",
                self._camera_id,
            )
        self._submit(CameraEvent(self._camera_id, event_type, occurred_at, snapshot))


class CameraWorker(threading.Thread):
    """Reads the stream of one camera and reports motion and cats. Reconnects with a growing delay when the stream is gone."""

    def __init__(
        self,
        camera: CameraInfo,
        config: WorkerConfig,
        detector_config: DetectorConfig,
        sender: EventSink,
        *,
        cat_finder: CatFinder | None = None,
        cat_config: CatConfig | None = None,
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
        self._processor = CameraProcessor(
            camera.id,
            detector_config,
            config.event_cooldown_seconds,
            sender.submit,
            cat_finder,
            cat_config,
        )

    def stop(self) -> None:
        """Ask the worker to finish. It may take up to the stream timeout if it is waiting for a frame."""
        self._stop_event.set()

    def run(self) -> None:
        backoff = Backoff(self._config.reconnect_min_seconds, self._config.reconnect_max_seconds)
        # Only the first failure of a series is a warning, the retries after it would just repeat it.
        failing = False
        while not self._stop_event.is_set():
            try:
                source = self._source_factory(self.camera.rtsp_url, self._config.stream_timeout_seconds)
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
                self._processor.finish()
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
                logger.exception("Camera %s: processing failed, reconnecting", self.camera.id)
                return
