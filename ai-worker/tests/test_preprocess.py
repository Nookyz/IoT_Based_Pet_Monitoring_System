import numpy as np

from app.preprocess import prepare


def test_color_frame_becomes_a_small_gray_image() -> None:
    frame = np.full((480, 640, 3), 100, dtype=np.uint8)

    image = prepare(frame, width=320, blur_kernel=5)

    assert image.shape == (240, 320)
    assert image.dtype == np.uint8


def test_gray_frame_is_accepted() -> None:
    frame = np.full((480, 640), 100, dtype=np.uint8)

    assert prepare(frame, width=320, blur_kernel=5).shape == (240, 320)


def test_a_narrow_frame_is_not_enlarged() -> None:
    frame = np.full((60, 100, 3), 100, dtype=np.uint8)

    assert prepare(frame, width=320, blur_kernel=5).shape == (60, 100)


def test_a_uniform_frame_stays_uniform() -> None:
    frame = np.full((480, 640, 3), (30, 120, 200), dtype=np.uint8)

    image = prepare(frame, width=320, blur_kernel=5)

    assert int(image.min()) == int(image.max())


def test_blur_reduces_noise() -> None:
    noise = np.random.default_rng(0).integers(0, 256, size=(240, 320), dtype=np.uint8)

    assert prepare(noise, width=320, blur_kernel=5).std() < noise.std() / 2
