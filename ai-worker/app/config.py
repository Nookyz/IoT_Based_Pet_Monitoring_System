"""Settings of the AI worker, read from environment variables."""

from collections.abc import Mapping
from dataclasses import dataclass


class ConfigError(ValueError):
    """An environment variable has a value that cannot be used."""


def _read_int(env: Mapping[str, str], name: str, default: int) -> int:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from None


def _read_float(env: Mapping[str, str], name: str, default: float) -> float:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        raise ConfigError(f"{name} must be a number, got {raw!r}") from None


@dataclass(frozen=True)
class DetectorConfig:
    # Frames are scaled to this width (the height keeps the aspect ratio) before they are compared.
    width: int = 320
    # Odd size of the Gaussian blur kernel that hides sensor noise.
    blur_kernel: int = 5
    # Share of every processed frame that is blended into the background. Higher means it forgets faster.
    alpha: float = 0.02
    # Minimal brightness difference (1..255) from the background for a pixel to count as changed.
    threshold: int = 25
    # A frame is moving when at least this percent of its pixels changed.
    min_area_percent: float = 0.5
    # Above this percent the whole scene changed (lights, exposure, a new stream): relearn, report no motion.
    max_area_percent: float = 50.0
    # Moving frames in a row that confirm motion, and quiet frames in a row that end it.
    confirm_frames: int = 3
    release_frames: int = 5

    def __post_init__(self) -> None:
        if self.width < 16:
            raise ConfigError("MOTION_WIDTH must be at least 16")
        if self.blur_kernel < 1 or self.blur_kernel % 2 == 0:
            raise ConfigError("MOTION_BLUR_KERNEL must be a positive odd number")
        if not 0 < self.alpha <= 1:
            raise ConfigError("MOTION_ALPHA must be above 0 and at most 1")
        if not 0 < self.threshold < 256:
            raise ConfigError("MOTION_THRESHOLD must be between 1 and 255")
        if not 0 < self.min_area_percent < self.max_area_percent <= 100:
            raise ConfigError("MOTION_MIN_AREA_PERCENT must be above 0 and below MOTION_MAX_AREA_PERCENT, which is at most 100")
        if self.confirm_frames < 1:
            raise ConfigError("MOTION_CONFIRM_FRAMES must be at least 1")
        if self.release_frames < 1:
            raise ConfigError("MOTION_RELEASE_FRAMES must be at least 1")

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "DetectorConfig":
        """Build the settings from environment variables. An unset or empty variable keeps its default."""
        defaults = cls()
        return cls(
            width=_read_int(env, "MOTION_WIDTH", defaults.width),
            blur_kernel=_read_int(env, "MOTION_BLUR_KERNEL", defaults.blur_kernel),
            alpha=_read_float(env, "MOTION_ALPHA", defaults.alpha),
            threshold=_read_int(env, "MOTION_THRESHOLD", defaults.threshold),
            min_area_percent=_read_float(env, "MOTION_MIN_AREA_PERCENT", defaults.min_area_percent),
            max_area_percent=_read_float(env, "MOTION_MAX_AREA_PERCENT", defaults.max_area_percent),
            confirm_frames=_read_int(env, "MOTION_CONFIRM_FRAMES", defaults.confirm_frames),
            release_frames=_read_int(env, "MOTION_RELEASE_FRAMES", defaults.release_frames),
        )


@dataclass(frozen=True)
class CatConfig:
    # Off: the model is not loaded and only motion is reported.
    enabled: bool = True
    model_path: str = "/models/rfdetr_nano.onnx"
    # Lowest score (0..1) that counts as a cat.
    threshold: float = 0.5
    # Pause between two looks for a cat while there is motion.
    check_seconds: float = 0.5
    # A motion event waits this long for a cat. If one is found, only the cat is reported.
    wait_seconds: float = 2.0

    def __post_init__(self) -> None:
        if not 0 < self.threshold < 1:
            raise ConfigError("CAT_THRESHOLD must be above 0 and below 1")
        if not self.check_seconds > 0:
            raise ConfigError("CAT_CHECK_SECONDS must be above 0")
        if not 0 <= self.wait_seconds <= 60:
            raise ConfigError("CAT_WAIT_SECONDS must be between 0 and 60")

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "CatConfig":
        """Build the settings from environment variables. An unset or empty variable keeps its default."""
        defaults = cls()
        switch = _read_text(env, "CAT_DETECTION", "on").lower()
        if switch not in ("on", "off"):
            raise ConfigError("CAT_DETECTION must be on or off")
        return cls(
            enabled=switch == "on",
            model_path=_read_text(env, "CAT_MODEL_PATH", defaults.model_path),
            threshold=_read_float(env, "CAT_THRESHOLD", defaults.threshold),
            check_seconds=_read_float(env, "CAT_CHECK_SECONDS", defaults.check_seconds),
            wait_seconds=_read_float(env, "CAT_WAIT_SECONDS", defaults.wait_seconds),
        )


_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


def _read_text(env: Mapping[str, str], name: str, default: str) -> str:
    return env.get(name, "").strip() or default


@dataclass(frozen=True)
class WorkerConfig:
    # Base URL of the Backend inside the Docker network, for example http://backend:8000.
    backend_url: str
    # The shared secret of internal services. Never log it.
    internal_token: str
    # Frames per second that are analysed. The rest of the stream is read and dropped.
    process_fps: float = 5.0
    # After an event, motion of the same camera creates no new event for this long. 0 turns the pause off.
    event_cooldown_seconds: float = 30.0
    # How often the camera list is fetched from the Backend.
    camera_refresh_seconds: float = 60.0
    # Opening a stream and waiting for a frame give up after this long.
    stream_timeout_seconds: float = 10.0
    # Reconnect delays double from the minimum to the maximum, like the reconnect rule of the device protocol.
    reconnect_min_seconds: float = 1.0
    reconnect_max_seconds: float = 30.0
    log_level: str = "INFO"

    def __post_init__(self) -> None:
        if not self.backend_url.startswith(("http://", "https://")):
            raise ConfigError("BACKEND_URL must start with http:// or https://")
        if not self.internal_token:
            raise ConfigError("INTERNAL_TOKEN must not be empty")
        if not 0 < self.process_fps <= 30:
            raise ConfigError("PROCESS_FPS must be above 0 and at most 30")
        if self.event_cooldown_seconds < 0:
            raise ConfigError("EVENT_COOLDOWN_SECONDS must not be negative")
        if self.camera_refresh_seconds <= 0:
            raise ConfigError("CAMERA_REFRESH_SECONDS must be above 0")
        if self.stream_timeout_seconds <= 0:
            raise ConfigError("STREAM_TIMEOUT_SECONDS must be above 0")
        if not 0 < self.reconnect_min_seconds <= self.reconnect_max_seconds:
            raise ConfigError("reconnect_min_seconds must be above 0 and not above reconnect_max_seconds")
        if self.log_level not in _LOG_LEVELS:
            raise ConfigError(f"LOG_LEVEL must be one of {', '.join(sorted(_LOG_LEVELS))}")

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "WorkerConfig":
        """Build the settings from environment variables. BACKEND_URL and INTERNAL_TOKEN are required."""
        backend_url = _read_text(env, "BACKEND_URL", "").rstrip("/")
        if not backend_url:
            raise ConfigError("BACKEND_URL is required")
        internal_token = _read_text(env, "INTERNAL_TOKEN", "")
        if not internal_token:
            raise ConfigError("INTERNAL_TOKEN is required")
        defaults = cls(backend_url=backend_url, internal_token=internal_token)
        return cls(
            backend_url=backend_url,
            internal_token=internal_token,
            process_fps=_read_float(env, "PROCESS_FPS", defaults.process_fps),
            event_cooldown_seconds=_read_float(env, "EVENT_COOLDOWN_SECONDS", defaults.event_cooldown_seconds),
            camera_refresh_seconds=_read_float(env, "CAMERA_REFRESH_SECONDS", defaults.camera_refresh_seconds),
            stream_timeout_seconds=_read_float(env, "STREAM_TIMEOUT_SECONDS", defaults.stream_timeout_seconds),
            log_level=_read_text(env, "LOG_LEVEL", defaults.log_level).upper(),
        )
