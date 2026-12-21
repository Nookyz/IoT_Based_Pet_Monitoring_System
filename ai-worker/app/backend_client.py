from datetime import datetime

import httpx

from app.models import BackendError, CameraInfo

_CAMERAS_PATH = "/api/v1/internal/cameras"
_EVENTS_PATH = "/api/v1/internal/events"


class BackendClient:
    """Talks to the Backend with the internal token. The contract is docs/api/backend-v1.md."""

    def __init__(
        self,
        base_url: str,
        token: str,
        timeout_seconds: float = 10.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {token}"},
            timeout=timeout_seconds,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def list_cameras(self) -> list[CameraInfo]:
        response = self._request("GET", _CAMERAS_PATH)
        try:
            return [
                CameraInfo(id=item["id"], rtsp_url=item["rtsp_url"])
                for item in response.json()
            ]
        except (ValueError, KeyError, TypeError):
            raise BackendError(
                f"GET {_CAMERAS_PATH} returned an unexpected body"
            ) from None

    def create_event(
        self, camera_id: str, occurred_at: datetime, snapshot: bytes | None
    ) -> None:
        """Create a motion event. `occurred_at` must be timezone aware."""
        data = {
            "camera_id": camera_id,
            "type": "motion",
            "occurred_at": occurred_at.isoformat(),
        }
        files = (
            {"snapshot": ("snapshot.jpg", snapshot, "image/jpeg")}
            if snapshot is not None
            else None
        )
        self._request("POST", _EVENTS_PATH, data=data, files=files)

    def _request(self, method: str, path: str, **kwargs: object) -> httpx.Response:
        try:
            response = self._client.request(method, path, **kwargs)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            raise BackendError(f"{method} {path} returned {status}", status) from None
        except httpx.HTTPError as exc:
            raise BackendError(
                f"{method} {path} failed: {type(exc).__name__}"
            ) from None
        return response
