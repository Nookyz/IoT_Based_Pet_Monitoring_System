import pytest
from fastapi.testclient import TestClient
from httpx import Response

from tests.conftest import ADMIN, INTERNAL
from tests.helpers import JPEG

URL = "/api/v1/pets"
MAX_PHOTO_BYTES = 1024 * 1024


def add_pet(client: TestClient, name: str = "Yuzik") -> dict:
    response = client.post(URL, json={"name": name}, headers=ADMIN)
    assert response.status_code == 201
    return response.json()


def put_photo(client: TestClient, pet_id: int, data: bytes) -> Response:
    return client.put(f"{URL}/{pet_id}/photo", files={"photo": ("photo.jpg", data, "image/jpeg")}, headers=ADMIN)


@pytest.mark.parametrize("headers", [{}, INTERNAL])
@pytest.mark.parametrize(
    ("method", "path"),
    [("GET", ""), ("POST", ""), ("PATCH", "/1"), ("DELETE", "/1"), ("GET", "/1/photo"), ("PUT", "/1/photo")],
)
def test_every_endpoint_requires_the_admin_token(client: TestClient, method: str, path: str, headers: dict[str, str]) -> None:
    assert client.request(method, URL + path, headers=headers).status_code == 401


def test_created_pets_are_listed_in_order(client: TestClient) -> None:
    first = add_pet(client, "  Юзик ")
    second = add_pet(client, "Second")

    assert first["name"] == "Юзик"
    assert first["photo_updated_at"] is None
    assert first["created_at"].endswith("Z")
    assert client.get(URL, headers=ADMIN).json() == [first, second]


@pytest.mark.parametrize("body", [{}, {"name": ""}, {"name": "   "}, {"name": "x" * 51}, {"name": None}])
def test_invalid_names_are_rejected(client: TestClient, body: dict) -> None:
    pet = add_pet(client)

    assert client.post(URL, json=body, headers=ADMIN).status_code == 422
    assert client.patch(f"{URL}/{pet['id']}", json=body, headers=ADMIN).status_code == 422


def test_rename_keeps_the_photo(client: TestClient) -> None:
    pet = add_pet(client)
    put_photo(client, pet["id"], JPEG)

    response = client.patch(f"{URL}/{pet['id']}", json={"name": "Юзик"}, headers=ADMIN)

    assert response.status_code == 200
    assert response.json()["name"] == "Юзик"
    assert response.json()["photo_updated_at"] is not None


def test_photo_can_be_set_replaced_and_read(client: TestClient) -> None:
    pet = add_pet(client)
    assert client.get(f"{URL}/{pet['id']}/photo", headers=ADMIN).status_code == 404

    first = put_photo(client, pet["id"], JPEG)
    second = put_photo(client, pet["id"], JPEG + b"new")

    assert first.status_code == second.status_code == 200
    assert second.json()["photo_updated_at"] > first.json()["photo_updated_at"]
    photo = client.get(f"{URL}/{pet['id']}/photo", headers=ADMIN)
    assert photo.content == JPEG + b"new"
    assert photo.headers["content-type"] == "image/jpeg"
    assert photo.headers["cache-control"] == "no-store"


def test_a_bad_photo_is_rejected_and_the_old_one_is_kept(client: TestClient) -> None:
    pet = add_pet(client)
    put_photo(client, pet["id"], JPEG)

    assert put_photo(client, pet["id"], b"\x89PNG").status_code == 422
    assert put_photo(client, pet["id"], JPEG.ljust(MAX_PHOTO_BYTES + 1, b"\0")).status_code == 413
    assert client.get(f"{URL}/{pet['id']}/photo", headers=ADMIN).content == JPEG
    assert put_photo(client, pet["id"], JPEG.ljust(MAX_PHOTO_BYTES, b"\0")).status_code == 200


def test_deleted_pet_is_gone(client: TestClient) -> None:
    pet = add_pet(client)
    path = f"{URL}/{pet['id']}"

    assert client.delete(path, headers=ADMIN).status_code == 204

    assert client.get(URL, headers=ADMIN).json() == []
    assert client.delete(path, headers=ADMIN).status_code == 404
    assert client.patch(path, json={"name": "x"}, headers=ADMIN).status_code == 404
    assert put_photo(client, pet["id"], JPEG).status_code == 404
