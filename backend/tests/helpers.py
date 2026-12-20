from pathlib import Path

from fastapi.testclient import TestClient
from httpx import Response

from tests.conftest import ADMIN, INTERNAL

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64 + b"\xff\xd9"


def register_camera(client: TestClient, camera_id: str = "sim-01") -> None:
    response = client.post(
        "/api/v1/cameras", json={"id": camera_id, "name": "Simulator"}, headers=ADMIN
    )
    assert response.status_code == 201


def post_event(
    client: TestClient,
    *,
    camera_id: str = "sim-01",
    event_type: str = "motion",
    occurred_at: str | None = "2026-12-19T10:15:30Z",
    snapshot: bytes | None = None,
    headers: dict[str, str] = INTERNAL,
) -> Response:
    data = {"camera_id": camera_id, "type": event_type}
    if occurred_at is not None:
        data["occurred_at"] = occurred_at
    files = (
        {"snapshot": ("snapshot.jpg", snapshot, "image/jpeg")}
        if snapshot is not None
        else None
    )
    return client.post(
        "/api/v1/internal/events", data=data, files=files, headers=headers
    )


def stored_files(snapshots_dir: Path) -> list[Path]:
    return list(snapshots_dir.rglob("*.jpg")) if snapshots_dir.exists() else []
