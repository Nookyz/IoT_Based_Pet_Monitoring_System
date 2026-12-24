import pytest

from app.config import CatConfig, ConfigError, DetectorConfig, WorkerConfig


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
    assert DetectorConfig.from_env({"MOTION_ALPHA": "", "MOTION_WIDTH": "  "}) == DetectorConfig()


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
def test_invalid_values_are_rejected_with_the_variable_name(name: str, value: str) -> None:
    with pytest.raises(ConfigError, match=name):
        DetectorConfig.from_env({name: value})


def test_invalid_values_are_rejected_when_built_directly() -> None:
    with pytest.raises(ConfigError):
        DetectorConfig(alpha=0)


REQUIRED = {
    "BACKEND_URL": "http://backend:8000",
    "INTERNAL_TOKEN": "secret-token-0123456789",
}


def test_worker_config_defaults() -> None:
    config = WorkerConfig.from_env(REQUIRED)

    assert config.backend_url == "http://backend:8000"
    assert config.internal_token == "secret-token-0123456789"
    assert config.process_fps == 5.0
    assert config.event_cooldown_seconds == 30.0
    assert config.camera_refresh_seconds == 60.0
    assert config.stream_timeout_seconds == 10.0
    assert config.log_level == "INFO"


def test_worker_config_reads_values_and_cleans_them_up() -> None:
    config = WorkerConfig.from_env(
        {
            "BACKEND_URL": "http://backend:8000/",
            "INTERNAL_TOKEN": "secret-token-0123456789",
            "PROCESS_FPS": "10",
            "EVENT_COOLDOWN_SECONDS": "0",
            "CAMERA_REFRESH_SECONDS": "15",
            "STREAM_TIMEOUT_SECONDS": "3.5",
            "LOG_LEVEL": "debug",
        }
    )

    assert config.backend_url == "http://backend:8000"
    assert config.process_fps == 10.0
    assert config.event_cooldown_seconds == 0.0
    assert config.camera_refresh_seconds == 15.0
    assert config.stream_timeout_seconds == 3.5
    assert config.log_level == "DEBUG"


@pytest.mark.parametrize("missing", ["BACKEND_URL", "INTERNAL_TOKEN"])
def test_worker_config_requires_the_backend_and_the_token(missing: str) -> None:
    env = {name: value for name, value in REQUIRED.items() if name != missing}

    with pytest.raises(ConfigError, match=missing):
        WorkerConfig.from_env(env)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("BACKEND_URL", "backend:8000"),
        ("PROCESS_FPS", "0"),
        ("PROCESS_FPS", "31"),
        ("PROCESS_FPS", "fast"),
        ("EVENT_COOLDOWN_SECONDS", "-1"),
        ("CAMERA_REFRESH_SECONDS", "0"),
        ("STREAM_TIMEOUT_SECONDS", "0"),
        ("LOG_LEVEL", "LOUD"),
    ],
)
def test_worker_config_rejects_invalid_values(name: str, value: str) -> None:
    with pytest.raises(ConfigError, match=name):
        WorkerConfig.from_env({**REQUIRED, name: value})


def test_the_token_is_not_shown_in_errors() -> None:
    with pytest.raises(ConfigError) as error:
        WorkerConfig.from_env({**REQUIRED, "PROCESS_FPS": "0"})

    assert REQUIRED["INTERNAL_TOKEN"] not in str(error.value)


def test_cat_config_defaults_and_values() -> None:
    assert CatConfig.from_env({"CAT_DETECTION": "", "CAT_THRESHOLD": ""}) == CatConfig()
    assert CatConfig.from_env(
        {
            "CAT_DETECTION": "OFF",
            "CAT_MODEL_PATH": "model.onnx",
            "CAT_THRESHOLD": "0.7",
            "CAT_CHECK_SECONDS": "1",
            "CAT_WAIT_SECONDS": "0",
        }
    ) == CatConfig(enabled=False, model_path="model.onnx", threshold=0.7, check_seconds=1.0, wait_seconds=0.0)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("CAT_DETECTION", "maybe"),
        ("CAT_THRESHOLD", "0"),
        ("CAT_THRESHOLD", "1"),
        ("CAT_THRESHOLD", "nan"),
        ("CAT_CHECK_SECONDS", "0"),
        ("CAT_WAIT_SECONDS", "-1"),
        ("CAT_WAIT_SECONDS", "61"),
    ],
)
def test_cat_config_rejects_invalid_values(name: str, value: str) -> None:
    with pytest.raises(ConfigError, match=name):
        CatConfig.from_env({name: value})
