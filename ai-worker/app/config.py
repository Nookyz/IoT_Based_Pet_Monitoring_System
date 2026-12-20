"""Settings of the motion detector, read from environment variables."""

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
            raise ConfigError(
                "MOTION_MIN_AREA_PERCENT must be above 0 and below MOTION_MAX_AREA_PERCENT, which is at most 100"
            )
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
            min_area_percent=_read_float(
                env, "MOTION_MIN_AREA_PERCENT", defaults.min_area_percent
            ),
            max_area_percent=_read_float(
                env, "MOTION_MAX_AREA_PERCENT", defaults.max_area_percent
            ),
            confirm_frames=_read_int(
                env, "MOTION_CONFIRM_FRAMES", defaults.confirm_frames
            ),
            release_frames=_read_int(
                env, "MOTION_RELEASE_FRAMES", defaults.release_frames
            ),
        )
