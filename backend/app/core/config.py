from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables."""

    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    database_url: str
    # Protects the management API (used by the frontend later, by a human for now).
    admin_token: str = Field(min_length=16)
    # Shared secret of internal services (ingest, AI worker). Never given to devices.
    internal_token: str = Field(min_length=16)
    # Browser-facing base URL of MediaMTX WebRTC, and the in-network RTSP base URL.
    stream_public_base: str = "http://localhost:8889"
    rtsp_internal_base: str = "rtsp://mediamtx:8554"
    # Directory for event snapshots. A Docker volume is mounted here in Compose.
    snapshots_dir: str = "/data/snapshots"
    # Events older than this are deleted with their snapshots. 0 keeps them forever.
    event_retention_days: int = Field(default=90, ge=0, le=3650)
    # Snapshots take most of the space, so they can go earlier than their events. 0 keeps them as long as the event.
    snapshot_retention_days: int = Field(default=7, ge=0, le=3650)
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
