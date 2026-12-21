from datetime import UTC, datetime
from urllib.parse import parse_qs

import httpx
import pytest

from app.backend_client import BackendClient
from app.models import BackendError, CameraInfo

TOKEN = "secret-token-0123456789"
WHEN = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)
JPEG = b"\xff\xd8\xff\xe0snapshot-bytes\xff\xd9"


def make_client(handler) -> BackendClient:
    return BackendClient(
        "http://backend:8000", TOKEN, transport=httpx.MockTransport(handler)
    )


def test_cameras_are_listed_with_the_internal_token() -> None:
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200, json=[{"id": "cam-a", "rtsp_url": "rtsp://mediamtx:8554/cam-a"}]
        )

    cameras = make_client(handler).list_cameras()

    assert cameras == [CameraInfo("cam-a", "rtsp://mediamtx:8554/cam-a")]
    assert seen[0].method == "GET"
    assert seen[0].url.path == "/api/v1/internal/cameras"
    assert seen[0].headers["authorization"] == f"Bearer {TOKEN}"


def test_an_event_with_a_snapshot_is_sent_as_multipart() -> None:
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request, request.read()))
        return httpx.Response(201, json={"id": 1})

    make_client(handler).create_event("cam-a", WHEN, JPEG)

    request, body = seen[0]
    assert request.method == "POST"
    assert request.url.path == "/api/v1/internal/events"
    assert request.headers["content-type"].startswith("multipart/form-data")
    assert b'name="camera_id"' in body and b"cam-a" in body
    assert b'name="type"' in body and b"motion" in body
    assert b'name="occurred_at"' in body and b"2026-12-20T10:00:00+00:00" in body
    assert b'name="snapshot"' in body and b'filename="snapshot.jpg"' in body
    assert b"Content-Type: image/jpeg" in body
    assert JPEG in body


def test_an_event_without_a_snapshot_is_sent_as_a_form() -> None:
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request, request.read()))
        return httpx.Response(201, json={"id": 1})

    make_client(handler).create_event("cam-a", WHEN, None)

    request, body = seen[0]
    assert request.headers["content-type"].startswith(
        "application/x-www-form-urlencoded"
    )
    assert parse_qs(body.decode()) == {
        "camera_id": ["cam-a"],
        "type": ["motion"],
        "occurred_at": ["2026-12-20T10:00:00+00:00"],
    }


@pytest.mark.parametrize(
    ("status", "retryable"),
    [(401, False), (404, False), (422, False), (500, True), (503, True)],
)
def test_an_error_status_becomes_a_backend_error(status: int, retryable: bool) -> None:
    client = make_client(lambda request: httpx.Response(status, json={"detail": "no"}))

    with pytest.raises(BackendError) as error:
        client.create_event("cam-a", WHEN, None)

    assert error.value.status_code == status
    assert error.value.retryable is retryable


def test_a_network_failure_is_retryable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    with pytest.raises(BackendError) as error:
        make_client(handler).list_cameras()

    assert error.value.status_code is None
    assert error.value.retryable


def test_an_unexpected_body_becomes_a_backend_error() -> None:
    for payload in ({"not": "a list"}, [{"id": "cam-a"}], ["text"]):
        client = make_client(
            lambda request, payload=payload: httpx.Response(200, json=payload)
        )
        with pytest.raises(BackendError):
            client.list_cameras()


def test_the_token_never_appears_in_errors() -> None:
    client = make_client(
        lambda request: httpx.Response(401, json={"detail": "bad token"})
    )

    with pytest.raises(BackendError) as error:
        client.list_cameras()

    assert TOKEN not in str(error.value)
