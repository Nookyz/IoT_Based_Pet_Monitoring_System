import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.main import app
from app.models.event import Event

ADMIN = {"Authorization": f"Bearer {os.environ['ADMIN_TOKEN']}"}
INTERNAL = {"Authorization": f"Bearer {os.environ['INTERNAL_TOKEN']}"}

# Deliberately not imported from the application: a change of the limit must break this test.
MAX_SNAPSHOT_BYTES = 1024 * 1024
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
):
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


def test_creates_event_without_snapshot(client: TestClient) -> None:
    register_camera(client)

    response = post_event(client)

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["camera_id"] == "sim-01"
    assert body["type"] == "motion"
    assert body["occurred_at"] == "2026-12-19T10:15:30Z"
    assert body["created_at"].endswith("Z")
    assert body["snapshot_url"] is None


def test_creates_event_with_snapshot_and_stores_the_file(
    client: TestClient, snapshots_dir: Path
) -> None:
    register_camera(client)

    response = post_event(client, snapshot=JPEG)

    assert response.status_code == 201
    body = response.json()
    assert body["snapshot_url"] == f"/api/v1/events/{body['id']}/snapshot"
    files = stored_files(snapshots_dir)
    assert len(files) == 1
    assert files[0].parent.name == "sim-01"
    assert files[0].read_bytes() == JPEG


def test_occurred_at_with_offset_is_answered_in_utc(client: TestClient) -> None:
    register_camera(client)

    response = post_event(client, occurred_at="2026-12-19T12:15:30+02:00")

    assert response.status_code == 201
    assert response.json()["occurred_at"] == "2026-12-19T10:15:30Z"


def test_requires_the_internal_token(client: TestClient, snapshots_dir: Path) -> None:
    register_camera(client)

    assert post_event(client, headers={}, snapshot=JPEG).status_code == 401
    assert post_event(client, headers=ADMIN, snapshot=JPEG).status_code == 401
    assert stored_files(snapshots_dir) == []


def test_unknown_camera_gives_404_and_stores_nothing(
    client: TestClient, snapshots_dir: Path
) -> None:
    response = post_event(client, camera_id="no-such-cam", snapshot=JPEG)

    assert response.status_code == 404
    assert stored_files(snapshots_dir) == []


def test_accepts_snapshot_of_exactly_the_limit(client: TestClient) -> None:
    register_camera(client)
    payload = b"\xff\xd8\xff" + b"\x00" * (MAX_SNAPSHOT_BYTES - 3)

    assert post_event(client, snapshot=payload).status_code == 201


def test_rejects_snapshot_over_the_limit(
    client: TestClient, snapshots_dir: Path
) -> None:
    register_camera(client)
    payload = b"\xff\xd8\xff" + b"\x00" * (MAX_SNAPSHOT_BYTES - 2)

    assert post_event(client, snapshot=payload).status_code == 413
    assert stored_files(snapshots_dir) == []


def test_rejects_snapshot_that_is_not_a_jpeg(
    client: TestClient, snapshots_dir: Path
) -> None:
    register_camera(client)

    response = post_event(client, snapshot=b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)

    assert response.status_code == 422
    assert stored_files(snapshots_dir) == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"event_type": "pet"},
        {"occurred_at": "2026-12-19T10:15:30"},
        {"occurred_at": "not a time"},
        {"occurred_at": None},
        {"camera_id": "Bad ID"},
    ],
)
def test_invalid_fields_are_rejected(
    client: TestClient, snapshots_dir: Path, overrides: dict
) -> None:
    register_camera(client)

    response = post_event(client, snapshot=JPEG, **overrides)

    assert response.status_code == 422
    assert stored_files(snapshots_dir) == []


def test_database_failure_removes_the_stored_snapshot(
    client: TestClient, snapshots_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    register_camera(client)

    def fail(self: Session) -> None:
        raise RuntimeError("database is down")

    monkeypatch.setattr(Session, "commit", fail)

    with pytest.raises(RuntimeError):
        post_event(client, snapshot=JPEG)
    assert stored_files(snapshots_dir) == []


def event_camera_ids() -> list[str]:
    """Read the camera ids of all stored events straight from the test database."""
    session = next(app.dependency_overrides[get_db]())
    try:
        return list(session.scalars(select(Event.camera_id).order_by(Event.id)))
    finally:
        session.close()


def test_deleting_a_camera_removes_its_events_and_snapshots(
    client: TestClient, snapshots_dir: Path
) -> None:
    register_camera(client, "cam-a")
    register_camera(client, "cam-b")
    assert post_event(client, camera_id="cam-a", snapshot=JPEG).status_code == 201
    assert post_event(client, camera_id="cam-a").status_code == 201
    assert post_event(client, camera_id="cam-b", snapshot=JPEG).status_code == 201

    assert client.delete("/api/v1/cameras/cam-a", headers=ADMIN).status_code == 204

    assert event_camera_ids() == ["cam-b"]
    assert not (snapshots_dir / "cam-a").exists()
    assert [path.parent.name for path in stored_files(snapshots_dir)] == ["cam-b"]
