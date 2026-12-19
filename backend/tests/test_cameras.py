import pytest
from fastapi.testclient import TestClient

from tests.conftest import ADMIN


def register(client: TestClient, camera_id: str = "cam-1", name: str = "Living room"):
    return client.post(
        "/api/v1/cameras", json={"id": camera_id, "name": name}, headers=ADMIN
    )


def test_management_api_requires_admin_token(client: TestClient) -> None:
    assert client.get("/api/v1/cameras").status_code == 401
    assert (
        client.get(
            "/api/v1/cameras", headers={"Authorization": "Bearer wrong"}
        ).status_code
        == 401
    )
    assert (
        client.get(
            "/api/v1/cameras", headers={"Authorization": "Basic abc"}
        ).status_code
        == 401
    )
    assert (
        client.post("/api/v1/cameras", json={"id": "a", "name": "b"}).status_code == 401
    )


def test_register_returns_token_and_stream_urls(client: TestClient) -> None:
    response = register(client)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] == "cam-1"
    assert body["name"] == "Living room"
    assert len(body["token"]) >= 32
    assert body["stream"] == {
        "webrtc_url": "http://media.test:8889/cam-1",
        "rtsp_url": "rtsp://mediamtx:8554/cam-1",
    }


def test_token_is_shown_only_on_registration(client: TestClient) -> None:
    register(client)
    for response in (
        client.get("/api/v1/cameras", headers=ADMIN),
        client.get("/api/v1/cameras/cam-1", headers=ADMIN),
    ):
        assert "token" not in response.text
        assert "token_hash" not in response.text


def test_duplicate_id_is_rejected(client: TestClient) -> None:
    assert register(client).status_code == 201
    assert register(client).status_code == 409


@pytest.mark.parametrize("bad_id", ["", "UPPER", "has space", "a/b", "x" * 33, "ü"])
def test_invalid_camera_id_is_rejected(client: TestClient, bad_id: str) -> None:
    assert register(client, camera_id=bad_id).status_code == 422


def test_blank_name_is_rejected(client: TestClient) -> None:
    assert register(client, name="   ").status_code == 422


def test_list_get_and_delete(client: TestClient) -> None:
    register(client, "cam-a", "A")
    register(client, "cam-b", "B")

    listed = client.get("/api/v1/cameras", headers=ADMIN).json()
    assert {camera["id"] for camera in listed} == {"cam-a", "cam-b"}

    assert client.get("/api/v1/cameras/cam-a", headers=ADMIN).json()["name"] == "A"
    assert client.get("/api/v1/cameras/missing", headers=ADMIN).status_code == 404

    assert client.delete("/api/v1/cameras/cam-a", headers=ADMIN).status_code == 204
    assert client.delete("/api/v1/cameras/cam-a", headers=ADMIN).status_code == 404
    assert [c["id"] for c in client.get("/api/v1/cameras", headers=ADMIN).json()] == [
        "cam-b"
    ]
