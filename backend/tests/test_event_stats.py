from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.services.stats_service import count_events
from tests.conftest import ADMIN, INTERNAL
from tests.helpers import post_event, register_camera

URL = "/api/v1/events/stats"
KYIV = ZoneInfo("Europe/Kyiv")
NOW = datetime(2026, 12, 25, 10, 0, tzinfo=UTC)


def count(days: int = 2, zone: ZoneInfo = KYIV, now: datetime = NOW, camera_id: str | None = None):
    with next(app.dependency_overrides[get_db]()) as db:
        return count_events(db, camera_id=camera_id, days=days, zone=zone, now=now)


def test_days_and_hours_are_those_of_the_timezone(client: TestClient) -> None:
    register_camera(client)
    post_event(client, event_type="cat", occurred_at="2026-12-23T21:59:59Z")  # 23:59:59 in Kyiv, too old
    post_event(client, event_type="cat", occurred_at="2026-12-23T22:00:00Z")  # midnight in Kyiv
    post_event(client, event_type="cat", occurred_at="2026-12-24T22:30:00Z")  # 00:30 of the next day in Kyiv
    post_event(client, event_type="motion", occurred_at="2026-12-25T06:00:00Z")  # 08:00

    by_day, by_hour = count()

    assert by_day == {date(2026, 12, 24): {"cat": 1}, date(2026, 12, 25): {"cat": 1, "motion": 1}}
    assert by_hour[0] == {"cat": 2}
    assert by_hour[8] == {"motion": 1}
    assert sum(sum(hour.values()) for hour in by_hour) == 3


def test_empty_days_are_included_in_order_across_a_clock_change(client: TestClient) -> None:
    by_day, by_hour = count(days=5, now=datetime(2026, 10, 27, 12, 0, tzinfo=UTC))

    assert list(by_day) == [date(2026, 10, day) for day in range(23, 28)]
    assert not any(by_day.values())
    assert len(by_hour) == 24


def test_other_cameras_and_future_events_are_left_out(client: TestClient) -> None:
    register_camera(client, "cam-a")
    register_camera(client, "cam-b")
    post_event(client, camera_id="cam-a", occurred_at="2026-12-25T06:00:00Z")
    post_event(client, camera_id="cam-b", occurred_at="2026-12-25T06:00:00Z")
    post_event(client, camera_id="cam-a", occurred_at="2027-01-01T06:00:00Z")

    assert sum(day["motion"] for day in count(camera_id="cam-a")[0].values()) == 1
    assert sum(day["motion"] for day in count()[0].values()) == 2


def test_response(client: TestClient) -> None:
    register_camera(client)
    post_event(client, event_type="cat", occurred_at=datetime.now(UTC).isoformat())

    # The old name of Europe/Kyiv, which browsers still report.
    response = client.get(URL, params={"days": 7, "tz": "Europe/Kiev", "camera_id": "sim-01"}, headers=ADMIN)

    assert response.status_code == 200
    body = response.json()
    assert len(body["days"]) == 7
    assert body["days"][-1] == {"date": datetime.now(KYIV).date().isoformat(), "motion": 0, "cat": 1}
    assert len(body["hours"]) == 24
    assert body["retention_days"] is None  # 0 in the tests: kept forever


@pytest.mark.parametrize(
    "params", [{"days": 0}, {"days": 366}, {"days": "x"}, {"tz": "Mars/Base"}, {"tz": "../../etc/passwd"}, {"tz": "Europe"}, {"tz": ""}, {"tz": "x" * 65}]
)
def test_invalid_parameters_are_rejected(client: TestClient, params: dict) -> None:
    assert client.get(URL, params=params, headers=ADMIN).status_code == 422


@pytest.mark.parametrize("headers", [{}, INTERNAL])
def test_requires_the_admin_token(client: TestClient, headers: dict[str, str]) -> None:
    assert client.get(URL, headers=headers).status_code == 401
