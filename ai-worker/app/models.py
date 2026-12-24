"""Plain data shared by the parts of the worker."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

# The types are part of the contract, see docs/api/backend-v1.md.
EventType = Literal["motion", "cat"]


@dataclass(frozen=True)
class CameraInfo:
    id: str
    # In-network RTSP address, as the Backend reports it.
    rtsp_url: str


@dataclass(frozen=True)
class CameraEvent:
    camera_id: str
    type: EventType
    occurred_at: datetime
    # JPEG bytes, or None when no snapshot could be made.
    snapshot: bytes | None


class BackendError(Exception):
    """The Backend could not be reached or refused a request."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code

    @property
    def retryable(self) -> bool:
        """A network failure or a server error may pass. A refusal (401, 404, 422) will not."""
        return self.status_code is None or self.status_code >= 500
