from fastapi.testclient import TestClient

from tests.conftest import ADMIN, INTERNAL

URL = "/api/v1/internal/device-auth"


def make_camera(client: TestClient) -> str:
    response = client.post(
        "/api/v1/cameras", json={"id": "cam-1", "name": "Cam"}, headers=ADMIN
    )
    return response.json()["token"]


def test_valid_token_is_accepted(client: TestClient) -> None:
    token = make_camera(client)
    response = client.post(
        URL, json={"camera_id": "cam-1", "token": token}, headers=INTERNAL
    )
    assert response.status_code == 200
    assert response.json() == {"camera_id": "cam-1"}


def test_wrong_token_is_rejected(client: TestClient) -> None:
    make_camera(client)
    response = client.post(
        URL, json={"camera_id": "cam-1", "token": "nope"}, headers=INTERNAL
    )
    assert response.status_code == 401


def test_unknown_camera_is_rejected(client: TestClient) -> None:
    response = client.post(
        URL, json={"camera_id": "ghost", "token": "x"}, headers=INTERNAL
    )
    assert response.status_code == 401


def test_token_of_another_camera_is_rejected(client: TestClient) -> None:
    token = make_camera(client)
    client.post("/api/v1/cameras", json={"id": "cam-2", "name": "Other"}, headers=ADMIN)
    response = client.post(
        URL, json={"camera_id": "cam-2", "token": token}, headers=INTERNAL
    )
    assert response.status_code == 401


def test_deleted_camera_token_stops_working(client: TestClient) -> None:
    token = make_camera(client)
    client.delete("/api/v1/cameras/cam-1", headers=ADMIN)
    response = client.post(
        URL, json={"camera_id": "cam-1", "token": token}, headers=INTERNAL
    )
    assert response.status_code == 401


def test_endpoint_requires_internal_token(client: TestClient) -> None:
    token = make_camera(client)
    body = {"camera_id": "cam-1", "token": token}
    assert client.post(URL, json=body).status_code == 401
    # The admin token must not work here: the two roles are separate.
    assert client.post(URL, json=body, headers=ADMIN).status_code == 401
