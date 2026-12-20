from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from tests.conftest import ADMIN, INTERNAL
from tests.helpers import JPEG, post_event, register_camera, stored_files


def get_events(client: TestClient, **params: str | int) -> Response:
    return client.get("/api/v1/events", params=params, headers=ADMIN)


def newest_first(events: list[dict]) -> list[dict]:
    return sorted(
        events, key=lambda event: (event["occurred_at"], event["id"]), reverse=True
    )


@pytest.fixture
def seeded(client: TestClient) -> list[dict]:
    """Five events of two cameras. Two of them share a timestamp to exercise the tie-break on id."""
    register_camera(client, "cam-a")
    register_camera(client, "cam-b")
    specs = [
        ("cam-a", "2026-12-19T10:00:00Z"),
        ("cam-a", "2026-12-19T10:05:00Z"),
        ("cam-a", "2026-12-19T10:10:00Z"),
        ("cam-a", "2026-12-19T10:10:00Z"),
        ("cam-b", "2026-12-19T10:07:00Z"),
    ]
    events = []
    for camera_id, occurred_at in specs:
        response = post_event(client, camera_id=camera_id, occurred_at=occurred_at)
        assert response.status_code == 201
        events.append(response.json())
    return events


@pytest.mark.parametrize(
    "path", ["/api/v1/events", "/api/v1/events/1", "/api/v1/events/1/snapshot"]
)
def test_reading_events_requires_the_admin_token(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 401
    assert client.get(path, headers=INTERNAL).status_code == 401


def test_list_is_newest_first_with_id_as_tie_break(
    client: TestClient, seeded: list[dict]
) -> None:
    response = get_events(client)

    assert response.status_code == 200
    body = response.json()
    assert body["items"] == newest_first(seeded)
    assert body["next_cursor"] is None


def test_list_filters_by_camera(client: TestClient, seeded: list[dict]) -> None:
    items = get_events(client, camera_id="cam-a").json()["items"]
    assert items == newest_first(
        [event for event in seeded if event["camera_id"] == "cam-a"]
    )

    empty = get_events(client, camera_id="no-such-cam").json()
    assert empty == {"items": [], "next_cursor": None}


def test_list_filters_by_type(client: TestClient, seeded: list[dict]) -> None:
    assert get_events(client, type="motion").json()["items"] == newest_first(seeded)
    assert get_events(client, type="pet").status_code == 422


def test_since_is_inclusive_and_until_is_exclusive(
    client: TestClient, seeded: list[dict]
) -> None:
    since = "2026-12-19T10:05:00Z"
    until = "2026-12-19T10:10:00Z"

    from_since = get_events(client, since=since).json()["items"]
    assert from_since == newest_first(
        [event for event in seeded if event["occurred_at"] >= since]
    )

    before_until = get_events(client, until=until).json()["items"]
    assert before_until == newest_first(
        [event for event in seeded if event["occurred_at"] < until]
    )

    window = get_events(client, since=since, until=until).json()["items"]
    assert [event["occurred_at"] for event in window] == [
        "2026-12-19T10:07:00Z",
        "2026-12-19T10:05:00Z",
    ]


def test_time_filter_accepts_an_offset(client: TestClient, seeded: list[dict]) -> None:
    # 12:05 at +02:00 is 10:05 UTC. The client has to encode the plus sign, httpx does it here.
    response = get_events(client, since="2026-12-19T12:05:00+02:00")

    assert response.status_code == 200
    assert (
        response.json()["items"]
        == get_events(client, since="2026-12-19T10:05:00Z").json()["items"]
    )


def test_pagination_returns_every_event_exactly_once(
    client: TestClient, seeded: list[dict]
) -> None:
    collected: list[int] = []
    sizes: list[int] = []
    cursor = None
    for _ in range(10):
        params: dict[str, str | int] = {"limit": 2}
        if cursor is not None:
            params["cursor"] = cursor
        body = get_events(client, **params).json()
        sizes.append(len(body["items"]))
        collected += [event["id"] for event in body["items"]]
        cursor = body["next_cursor"]
        if cursor is None:
            break
    else:
        pytest.fail("pagination did not finish")

    assert collected == [event["id"] for event in newest_first(seeded)]
    assert sizes == [2, 2, 1]


def test_next_cursor_is_empty_only_on_the_last_page(
    client: TestClient, seeded: list[dict]
) -> None:
    assert get_events(client, limit=5).json()["next_cursor"] is None
    assert get_events(client, limit=4).json()["next_cursor"] is not None


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"since": "2026-12-19T10:05:00"},
        {"until": "2026-12-19T10:05:00"},
        {"since": "not a time"},
        {"cursor": "garbage"},
        {"cursor": "!!!"},
    ],
)
def test_invalid_query_is_rejected(
    client: TestClient, seeded: list[dict], params: dict
) -> None:
    assert get_events(client, **params).status_code == 422


def test_get_one_event(client: TestClient, seeded: list[dict]) -> None:
    event = seeded[1]

    response = client.get(f"/api/v1/events/{event['id']}", headers=ADMIN)

    assert response.status_code == 200
    assert response.json() == event


def test_get_missing_or_invalid_event(client: TestClient, seeded: list[dict]) -> None:
    assert client.get("/api/v1/events/9999", headers=ADMIN).status_code == 404
    assert client.get("/api/v1/events/0", headers=ADMIN).status_code == 422
    assert client.get("/api/v1/events/99999999999", headers=ADMIN).status_code == 422
    assert client.get("/api/v1/events/abc", headers=ADMIN).status_code == 422


def test_snapshot_is_served_as_jpeg(client: TestClient) -> None:
    register_camera(client)
    event = post_event(client, snapshot=JPEG).json()

    response = client.get(event["snapshot_url"], headers=ADMIN)

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert response.headers["cache-control"] == "private, max-age=86400"
    assert response.content == JPEG


def test_snapshot_is_404_without_a_snapshot_or_event(client: TestClient) -> None:
    register_camera(client)
    event = post_event(client).json()

    assert (
        client.get(f"/api/v1/events/{event['id']}/snapshot", headers=ADMIN).status_code
        == 404
    )
    assert client.get("/api/v1/events/9999/snapshot", headers=ADMIN).status_code == 404


def test_snapshot_is_404_when_the_file_is_gone(
    client: TestClient, snapshots_dir: Path
) -> None:
    register_camera(client)
    event = post_event(client, snapshot=JPEG).json()
    stored_files(snapshots_dir)[0].unlink()

    assert client.get(event["snapshot_url"], headers=ADMIN).status_code == 404
