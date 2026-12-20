import numpy as np

from app.config import DetectorConfig
from app.detector import MotionDetector, MotionResult

HEIGHT, WIDTH = 90, 160
BACKGROUND = 64
BOX = 200


def scene(
    box_x: int | None = None, box_size: int = 30, value: int = BACKGROUND
) -> np.ndarray:
    image = np.full((HEIGHT, WIDTH), value, dtype=np.uint8)
    if box_x is not None:
        image[30 : 30 + box_size, box_x : box_x + box_size] = BOX
    return image


def learn(detector: MotionDetector, frames: int = 5) -> None:
    for _ in range(frames):
        detector.update(scene())


def test_the_first_frame_only_learns_the_background() -> None:
    result = MotionDetector(DetectorConfig()).update(scene())

    assert result == MotionResult(
        changed_percent=0.0, active=False, started=False, scene_changed=False
    )


def test_a_still_scene_with_noise_gives_no_motion() -> None:
    rng = np.random.default_rng(0)
    detector = MotionDetector(DetectorConfig())
    results = []
    for _ in range(100):
        noisy = scene().astype(np.int16) + rng.integers(-3, 4, size=(HEIGHT, WIDTH))
        results.append(detector.update(noisy.astype(np.uint8)))

    assert not any(result.active or result.started for result in results)
    assert max(result.changed_percent for result in results) == 0.0


def test_motion_is_confirmed_once_after_the_confirm_frames() -> None:
    detector = MotionDetector(DetectorConfig(confirm_frames=3))
    learn(detector)

    results = [detector.update(scene(box_x=10 + 20 * step)) for step in range(6)]

    assert [result.started for result in results] == [
        False,
        False,
        True,
        False,
        False,
        False,
    ]
    assert [result.active for result in results] == [
        False,
        False,
        True,
        True,
        True,
        True,
    ]
    assert all(result.changed_percent > 5 for result in results)


def test_motion_ends_after_the_release_frames() -> None:
    detector = MotionDetector(DetectorConfig(confirm_frames=2, release_frames=5))
    learn(detector)
    for step in range(4):
        detector.update(scene(box_x=10 + 20 * step))

    quiet = [detector.update(scene()) for _ in range(5)]

    assert [result.active for result in quiet] == [True, True, True, True, False]
    assert not any(result.started for result in quiet)


def test_a_short_blip_is_not_confirmed() -> None:
    detector = MotionDetector(DetectorConfig(confirm_frames=3))
    learn(detector)

    blip = [
        detector.update(scene(box_x=40)),
        detector.update(scene(box_x=60)),
        detector.update(scene()),
    ]
    after = [detector.update(scene()) for _ in range(5)]

    assert not any(result.active or result.started for result in blip + after)


def test_a_change_smaller_than_the_minimal_area_is_ignored() -> None:
    detector = MotionDetector(DetectorConfig(min_area_percent=0.5))
    learn(detector)

    # 5 x 5 pixels are 0.17 percent of the frame.
    results = [detector.update(scene(box_x=40, box_size=5)) for _ in range(10)]

    assert not any(result.active for result in results)
    assert all(0 < result.changed_percent < 0.5 for result in results)


def test_an_object_that_stops_fades_into_the_background() -> None:
    detector = MotionDetector(DetectorConfig())
    learn(detector)

    results = [detector.update(scene(box_x=60)) for _ in range(200)]

    assert sum(result.started for result in results) == 1
    assert results[5].active
    assert not results[-1].active


def test_a_change_of_the_whole_picture_relearns_instead_of_reporting_motion() -> None:
    detector = MotionDetector(DetectorConfig())
    learn(detector)

    jump = detector.update(scene(value=200))
    after = [detector.update(scene(value=200)) for _ in range(10)]

    assert jump.scene_changed
    assert not jump.started and not jump.active
    assert not any(result.active or result.scene_changed for result in after)


def test_a_change_of_the_image_size_starts_over() -> None:
    detector = MotionDetector(DetectorConfig())
    learn(detector)

    result = detector.update(np.full((45, 80), BACKGROUND, dtype=np.uint8))

    assert result == MotionResult(
        changed_percent=0.0, active=False, started=False, scene_changed=False
    )
