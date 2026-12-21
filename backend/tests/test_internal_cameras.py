import pytest
from fastapi.testclient import TestClient

from tests.conftest import ADMIN, INTERNAL
from tests.helpers import register_camera

URL = "/api/v1/internal/cameras"


@pytest.mark.parametrize("headers", [{}, ADMIN, {"Authorization": "Bearer wrong"}])
def test_requires_the_internal_token(
    client: TestClient, headers: dict[str, str]
) -> None:
    assert client.get(URL, headers=headers).status_code == 401


def test_empty_list_without_cameras(client: TestClient) -> None:
    response = client.get(URL, headers=INTERNAL)

    assert response.status_code == 200
    assert response.json() == []


def test_lists_cameras_with_their_rtsp_address_only(client: TestClient) -> None:
    register_camera(client, "cam-a")
    register_camera(client, "cam-b")

    response = client.get(URL, headers=INTERNAL)

    assert response.status_code == 200
    assert sorted(response.json(), key=lambda camera: camera["id"]) == [
        {"id": "cam-a", "rtsp_url": "rtsp://mediamtx:8554/cam-a"},
        {"id": "cam-b", "rtsp_url": "rtsp://mediamtx:8554/cam-b"},
    ]
    assert "token" not in response.text
    assert "name" not in response.text


def test_deleted_camera_disappears_from_the_list(client: TestClient) -> None:
    register_camera(client, "cam-a")
    register_camera(client, "cam-b")
    assert client.delete("/api/v1/cameras/cam-a", headers=ADMIN).status_code == 204

    assert [camera["id"] for camera in client.get(URL, headers=INTERNAL).json()] == [
        "cam-b"
    ]
