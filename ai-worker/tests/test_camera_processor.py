from datetime import UTC, datetime, timedelta

import numpy as np

from app.camera_worker import CameraProcessor
from app.config import CatConfig, DetectorConfig
from app.models import CameraEvent

STEP = 0.25
START = datetime(2026, 12, 25, 10, 0, tzinfo=UTC)
CONFIG = CatConfig(check_seconds=0.5, wait_seconds=2.0)


class FakeFinder:
    """Finds a cat on the looks whose numbers (from 1) are listed."""

    def __init__(self, *cat_looks: int, error: bool = False) -> None:
        self.cat_looks = cat_looks
        self.error = error
        self.looks: list[float] = []
        self.now = 0.0

    def find(self, frame: np.ndarray) -> float | None:
        self.looks.append(self.now)
        if self.error:
            raise RuntimeError("the model is broken")
        return 0.9 if len(self.looks) in self.cat_looks else None


class Scene:
    def __init__(self, finder: FakeFinder, cooldown: float = 30.0) -> None:
        self.finder = finder
        self.events: list[CameraEvent] = []
        self.processor = CameraProcessor("cam-a", DetectorConfig(), cooldown, self._submit, finder, CONFIG)
        self.now = 0.0
        self.step = 0
        self.play(still=2)

    def _submit(self, event: CameraEvent) -> bool:
        self.events.append(event)
        return True

    def play(self, *, moving: float = 0, still: float = 0) -> None:
        """Show a moving box for some seconds, then an empty picture."""
        for is_moving in [True] * int(moving / STEP) + [False] * int(still / STEP):
            frame = np.full((90, 160, 3), 64, dtype=np.uint8)
            if is_moving:
                self.step += 1
                x = self.step * 20 % 120
                frame[30:60, x : x + 30] = 200
            self.now += STEP
            self.finder.now = self.now
            self.processor.handle(frame, self.now, START + timedelta(seconds=self.now))

    @property
    def types(self) -> list[str]:
        return [event.type for event in self.events]


def test_a_cat_replaces_the_motion_event() -> None:
    scene = Scene(FakeFinder(2))
    scene.play(moving=5, still=5)

    assert scene.types == ["cat"]
    assert scene.events[0].occurred_at == START + timedelta(seconds=scene.finder.looks[1])
    assert scene.events[0].snapshot is not None


def test_motion_without_a_cat_is_reported_with_the_time_it_began() -> None:
    scene = Scene(FakeFinder())
    scene.play(moving=5, still=5)

    assert scene.types == ["motion"]
    assert scene.events[0].occurred_at == START + timedelta(seconds=scene.finder.looks[0])


def test_short_motion_is_reported_when_it_ends() -> None:
    scene = Scene(FakeFinder())
    scene.play(moving=1, still=5)

    assert scene.types == ["motion"]


def test_a_cat_that_comes_later_is_reported_after_the_motion_event() -> None:
    scene = Scene(FakeFinder(8))
    scene.play(moving=6, still=5)

    assert scene.types == ["motion", "cat"]


def test_after_a_cat_the_camera_is_quiet_for_the_cooldown() -> None:
    scene = Scene(FakeFinder(1, 2, 3, 4, 5, 6))
    scene.play(moving=5, still=5)
    scene.play(moving=5, still=5)

    assert scene.types == ["cat"]
    assert len(scene.finder.looks) == 1  # no work for the model during the cooldown


def test_a_cat_is_reported_again_after_the_cooldown() -> None:
    scene = Scene(FakeFinder(1, 2), cooldown=8)
    scene.play(moving=3, still=10)
    scene.play(moving=3, still=5)

    assert scene.types == ["cat", "cat"]


def test_the_model_is_not_used_without_motion_and_not_on_every_frame() -> None:
    scene = Scene(FakeFinder())
    scene.play(still=20)
    assert scene.finder.looks == []

    scene.play(moving=5)
    looks = scene.finder.looks
    assert len(looks) > 3
    assert all(later - earlier >= 0.5 for earlier, later in zip(looks, looks[1:], strict=False))


def test_a_broken_model_does_not_stop_motion_events() -> None:
    scene = Scene(FakeFinder(error=True))
    scene.play(moving=5, still=5)

    assert scene.types == ["motion"]


def test_motion_is_not_lost_when_the_stream_ends_while_looking_for_a_cat() -> None:
    scene = Scene(FakeFinder())
    scene.play(moving=1)
    assert scene.types == []

    scene.processor.finish()

    assert scene.types == ["motion"]
