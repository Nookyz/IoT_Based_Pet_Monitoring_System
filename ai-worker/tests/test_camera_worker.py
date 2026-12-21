from datetime import UTC, datetime

import numpy as np

from app.camera_worker import CameraWorker
from app.config import DetectorConfig, WorkerConfig
from app.frame_source import SourceError
from app.models import CameraInfo, MotionEvent

HEIGHT, WIDTH = 90, 160
FRAME_SECONDS = 0.25  # slower than the 5 fps analysis, so every frame is analysed
NOW = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)
CAMERA = CameraInfo("cam-a", "rtsp://mediamtx:8554/cam-a")


def frame(box_x: int | None = None) -> np.ndarray:
    image = np.full((HEIGHT, WIDTH, 3), 64, dtype=np.uint8)
    if box_x is not None:
        image[30:60, box_x : box_x + 30] = 200
    return image


def still(count: int) -> list[np.ndarray]:
    return [frame() for _ in range(count)]


def crossing() -> list[np.ndarray]:
    return [frame(box_x=10 + 20 * step) for step in range(6)]


def with_motion(before: int = 8, after: int = 10) -> list[np.ndarray]:
    return still(before) + crossing() + still(after)


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class FakeSource:
    def __init__(self, frames: list[np.ndarray], clock: FakeClock) -> None:
        self._frames = list(frames)
        self._clock = clock
        self.closed = False

    def read(self) -> np.ndarray | None:
        if not self._frames:
            return None
        self._clock.now += FRAME_SECONDS
        return self._frames.pop(0)

    def close(self) -> None:
        self.closed = True


class FakeSender:
    def __init__(self, failures: int = 0) -> None:
        self.events: list[MotionEvent] = []
        self.failures = failures

    def submit(self, event: MotionEvent) -> bool:
        if self.failures:
            self.failures -= 1
            raise RuntimeError("bug in the sender")
        self.events.append(event)
        return True


class Connections:
    """Hands out one scripted connection per open. An entry can be a list of frames or an error."""

    def __init__(
        self, clock: FakeClock, *script: list[np.ndarray] | SourceError
    ) -> None:
        self.clock = clock
        self.script = list(script)
        self.sources: list[FakeSource] = []
        self.opened = 0
        self.worker: CameraWorker | None = None

    def __call__(self, url: str, timeout_seconds: float) -> FakeSource:
        self.opened += 1
        if not self.script:
            assert self.worker is not None
            self.worker.stop()
            raise SourceError("script finished")
        item = self.script.pop(0)
        if isinstance(item, SourceError):
            raise item
        source = FakeSource(item, self.clock)
        self.sources.append(source)
        return source


def run_worker(
    *script: list[np.ndarray] | SourceError,
    cooldown: float = 30.0,
    sender: FakeSender | None = None
):
    clock = FakeClock()
    connections = Connections(clock, *script)
    sender = sender or FakeSender()
    config = WorkerConfig(
        backend_url="http://backend:8000",
        internal_token="secret-token-0123456789",
        event_cooldown_seconds=cooldown,
        reconnect_min_seconds=0.001,
        reconnect_max_seconds=0.002,
    )
    worker = CameraWorker(
        CAMERA,
        config,
        DetectorConfig(),
        sender,
        source_factory=connections,
        clock=clock,
        wall_clock=lambda: NOW,
    )
    connections.worker = worker
    worker.run()
    return sender, connections


def test_motion_creates_one_event_with_a_snapshot() -> None:
    sender, connections = run_worker(with_motion())

    assert len(sender.events) == 1
    event = sender.events[0]
    assert event.camera_id == "cam-a"
    assert event.occurred_at == NOW
    assert event.snapshot is not None and event.snapshot.startswith(b"\xff\xd8\xff")
    assert connections.sources[0].closed


def test_a_still_scene_creates_no_event() -> None:
    sender, _ = run_worker(still(40))

    assert sender.events == []


def test_a_second_burst_inside_the_cooldown_creates_no_second_event() -> None:
    sender, _ = run_worker(with_motion() + crossing() + still(10), cooldown=30)

    assert len(sender.events) == 1


def test_a_second_burst_after_the_cooldown_creates_a_second_event() -> None:
    sender, _ = run_worker(with_motion() + crossing() + still(10), cooldown=1)

    assert len(sender.events) == 2


def test_a_lost_stream_is_reopened() -> None:
    sender, connections = run_worker(still(10), with_motion())

    assert connections.opened == 3  # the last open ends the script and stops the worker
    assert all(source.closed for source in connections.sources)
    assert len(sender.events) == 1


def test_a_missing_stream_is_retried_until_it_appears() -> None:
    sender, connections = run_worker(
        SourceError("not found"), SourceError("not found"), with_motion()
    )

    assert connections.opened == 4
    assert len(sender.events) == 1


def test_a_failure_while_processing_reconnects_instead_of_stopping() -> None:
    sender, connections = run_worker(
        with_motion(), with_motion(), cooldown=0, sender=FakeSender(failures=1)
    )

    assert connections.opened == 3
    assert len(sender.events) == 1


def test_frames_between_analysis_moments_are_dropped() -> None:
    clock = FakeClock()
    connections = Connections(clock, with_motion())
    analysed = []
    config = WorkerConfig(
        backend_url="http://backend:8000",
        internal_token="secret-token-0123456789",
        process_fps=1.0,  # one analysed frame per second, the source delivers four
        reconnect_min_seconds=0.001,
        reconnect_max_seconds=0.002,
    )
    worker = CameraWorker(
        CAMERA,
        config,
        DetectorConfig(),
        FakeSender(),
        source_factory=connections,
        clock=clock,
        wall_clock=lambda: NOW,
    )
    connections.worker = worker
    original = worker._processor.handle

    def spy(frame: np.ndarray, now: float, occurred_at: datetime) -> None:
        analysed.append(now)
        original(frame, now, occurred_at)

    worker._processor.handle = spy

    worker.run()

    frames_read = len(with_motion())
    assert len(analysed) < frames_read / 3
    assert all(
        later - earlier >= 1.0
        for earlier, later in zip(analysed, analysed[1:], strict=False)
    )
