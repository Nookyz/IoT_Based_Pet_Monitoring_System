import pytest

from app.config import ConfigError, DetectorConfig


def test_empty_environment_gives_the_defaults() -> None:
    assert DetectorConfig.from_env({}) == DetectorConfig()


def test_values_are_read_from_the_environment() -> None:
    config = DetectorConfig.from_env(
        {
            "MOTION_WIDTH": "160",
            "MOTION_BLUR_KERNEL": "3",
            "MOTION_ALPHA": "0.1",
            "MOTION_THRESHOLD": "30",
            "MOTION_MIN_AREA_PERCENT": "1.5",
            "MOTION_MAX_AREA_PERCENT": "60",
            "MOTION_CONFIRM_FRAMES": "2",
            "MOTION_RELEASE_FRAMES": "7",
        }
    )

    assert config == DetectorConfig(
        width=160,
        blur_kernel=3,
        alpha=0.1,
        threshold=30,
        min_area_percent=1.5,
        max_area_percent=60.0,
        confirm_frames=2,
        release_frames=7,
    )


def test_an_empty_value_keeps_the_default() -> None:
    # Compose passes an unset variable as an empty string.
    assert (
        DetectorConfig.from_env({"MOTION_ALPHA": "", "MOTION_WIDTH": "  "})
        == DetectorConfig()
    )


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("MOTION_WIDTH", "abc"),
        ("MOTION_WIDTH", "8"),
        ("MOTION_BLUR_KERNEL", "4"),
        ("MOTION_BLUR_KERNEL", "0"),
        ("MOTION_ALPHA", "0"),
        ("MOTION_ALPHA", "1.5"),
        ("MOTION_ALPHA", "nan"),
        ("MOTION_THRESHOLD", "0"),
        ("MOTION_THRESHOLD", "256"),
        ("MOTION_MIN_AREA_PERCENT", "0"),
        ("MOTION_MIN_AREA_PERCENT", "50"),
        ("MOTION_MAX_AREA_PERCENT", "101"),
        ("MOTION_CONFIRM_FRAMES", "0"),
        ("MOTION_RELEASE_FRAMES", "-1"),
    ],
)
def test_invalid_values_are_rejected_with_the_variable_name(
    name: str, value: str
) -> None:
    with pytest.raises(ConfigError, match=name):
        DetectorConfig.from_env({name: value})


def test_invalid_values_are_rejected_when_built_directly() -> None:
    with pytest.raises(ConfigError):
        DetectorConfig(alpha=0)
