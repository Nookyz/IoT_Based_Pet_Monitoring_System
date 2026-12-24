from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.services import camera_service
from tests.conftest import ADMIN, INTERNAL
from tests.helpers import register_camera

URL = "/api/v1/internal/cameras/seen"
NOW = datetime(2026, 12, 24, 10, 0, tzinfo=UTC)


def report(client: TestClient, *camera_ids: str) -> None:
    assert client.post(URL, json={"camera_ids": list(camera_ids)}, headers=INTERNAL).status_code == 204


def read(client: TestClient, camera_id: str) -> dict:
    response = client.get(f"/api/v1/cameras/{camera_id}", headers=ADMIN)
    assert response.status_code == 200
    return response.json()


@pytest.mark.parametrize("headers", [{}, ADMIN, {"Authorization": "Bearer wrong"}])
def test_requires_the_internal_token(client: TestClient, headers: dict[str, str]) -> None:
    assert client.post(URL, json={"camera_ids": []}, headers=headers).status_code == 401


def test_new_camera_is_offline_and_was_never_seen(client: TestClient) -> None:
    register_camera(client, "cam-a")

    camera = read(client, "cam-a")

    assert camera["online"] is False
    assert camera["last_seen_at"] is None


def test_reported_camera_is_online_and_others_are_not(client: TestClient) -> None:
    register_camera(client, "cam-a")
    register_camera(client, "cam-b")

    report(client, "cam-a")

    listed = {camera["id"]: camera for camera in client.get("/api/v1/cameras", headers=ADMIN).json()}
    assert listed["cam-a"]["online"] is True
    assert listed["cam-a"]["last_seen_at"].endswith("Z")
    assert listed["cam-b"]["online"] is False
    assert listed["cam-b"]["last_seen_at"] is None


def test_camera_goes_offline_but_keeps_the_last_seen_time(client: TestClient) -> None:
    register_camera(client, "cam-a")
    with next(app.dependency_overrides[get_db]()) as db:
        camera_service.mark_seen(db, ["cam-a"], NOW)

    camera = read(client, "cam-a")

    assert camera["online"] is False
    assert camera["last_seen_at"] == "2026-12-24T10:00:00Z"


def test_unknown_cameras_are_ignored(client: TestClient) -> None:
    register_camera(client, "cam-a")

    report(client, "deleted", "cam-a")

    assert read(client, "cam-a")["online"] is True


@pytest.mark.parametrize("body", [{}, {"camera_ids": "cam-a"}, {"camera_ids": ["Bad Id"]}, {"camera_ids": ["a"] * 1001}])
def test_invalid_body_is_rejected(client: TestClient, body: dict) -> None:
    assert client.post(URL, json=body, headers=INTERNAL).status_code == 422


def test_online_limit() -> None:
    limit = camera_service.ONLINE_TIMEOUT
    assert camera_service.is_online(NOW - limit, NOW) is True
    assert camera_service.is_online(NOW - limit - timedelta(seconds=1), NOW) is False
    assert camera_service.is_online(None, NOW) is False
