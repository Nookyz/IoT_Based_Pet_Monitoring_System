from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Event as StopSignal
from threading import enumerate as list_threads

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.main import app, create_app
from app.services import retention_service
from tests.conftest import ADMIN
from tests.helpers import JPEG, post_event, register_camera, stored_files

CUTOFF = datetime(2026, 12, 19, 10, 0, tzinfo=UTC)


def open_session() -> Session:
    return next(app.dependency_overrides[get_db]())


def cleanup(snapshots_dir: Path, stop: StopSignal | None = None) -> int:
    with open_session() as db:
        return retention_service.delete_events_before(db, snapshots_dir, CUTOFF, stop)


def remaining(client: TestClient) -> list[str]:
    return [event["occurred_at"] for event in client.get("/api/v1/events", headers=ADMIN).json()["items"]]


def test_deletes_only_events_before_the_cutoff_with_their_snapshots(client: TestClient, snapshots_dir: Path) -> None:
    register_camera(client)
    for occurred_at in ("2026-12-19T09:59:59Z", "2026-12-19T10:00:00Z", "2026-12-19T10:00:01Z"):
        assert post_event(client, occurred_at=occurred_at, snapshot=JPEG).status_code == 201

    assert cleanup(snapshots_dir) == 1

    assert remaining(client) == ["2026-12-19T10:00:01Z", "2026-12-19T10:00:00Z"]
    assert len(stored_files(snapshots_dir)) == 2


def test_deletes_a_backlog_larger_than_one_batch(client: TestClient, snapshots_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(retention_service, "BATCH_SIZE", 2)
    register_camera(client)
    for _ in range(5):
        post_event(client, occurred_at="2026-12-01T00:00:00Z")

    assert cleanup(snapshots_dir) == 5
    assert remaining(client) == []


def test_missing_snapshot_file_does_not_stop_the_cleanup(client: TestClient, snapshots_dir: Path) -> None:
    register_camera(client)
    post_event(client, occurred_at="2026-12-01T00:00:00Z", snapshot=JPEG)
    post_event(client, occurred_at="2026-12-02T00:00:00Z", snapshot=JPEG)
    stored_files(snapshots_dir)[0].unlink()

    assert cleanup(snapshots_dir) == 2
    assert stored_files(snapshots_dir) == []


def test_undeletable_snapshot_is_logged_and_the_rest_is_cleaned(
    client: TestClient, snapshots_dir: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    register_camera(client)
    post_event(client, occurred_at="2026-12-01T00:00:00Z", snapshot=JPEG)
    post_event(client, occurred_at="2026-12-02T00:00:00Z", snapshot=JPEG)
    locked = stored_files(snapshots_dir)[0].resolve()
    unlink = Path.unlink

    def fail_for_locked(self: Path, missing_ok: bool = False) -> None:
        if self == locked:
            raise PermissionError("locked")
        unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", fail_for_locked)

    assert cleanup(snapshots_dir) == 2
    assert remaining(client) == []
    assert [path.resolve() for path in stored_files(snapshots_dir)] == [locked]
    assert "Could not delete" in caplog.text


def test_snapshot_path_outside_the_directory_is_not_deleted(tmp_path: Path) -> None:
    root = tmp_path / "snapshots"
    root.mkdir()
    outside = tmp_path / "outside.jpg"
    outside.write_bytes(JPEG)

    retention_service._delete_snapshot(root.resolve(), "../outside.jpg")

    assert outside.exists()


def test_database_failure_keeps_the_snapshots(client: TestClient, snapshots_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    register_camera(client)
    post_event(client, occurred_at="2026-12-01T00:00:00Z", snapshot=JPEG)

    def fail(self: Session) -> None:
        raise RuntimeError("database is down")

    with monkeypatch.context() as patch:
        patch.setattr(Session, "commit", fail)
        with pytest.raises(RuntimeError):
            cleanup(snapshots_dir)

    assert len(remaining(client)) == 1
    assert len(stored_files(snapshots_dir)) == 1


def test_stops_when_asked(client: TestClient, snapshots_dir: Path) -> None:
    register_camera(client)
    post_event(client, occurred_at="2026-12-01T00:00:00Z")
    stop = StopSignal()
    stop.set()

    assert cleanup(snapshots_dir, stop) == 0


class StopAfter(StopSignal):
    """Stops the loop after the given number of runs, without waiting."""

    def __init__(self, runs: int) -> None:
        super().__init__()
        self.runs = runs

    def wait(self, timeout: float | None = None) -> bool:
        self.runs -= 1
        if self.runs == 0:
            self.set()
        return self.is_set()


def test_loop_uses_the_retention_period_and_survives_a_failure(client: TestClient, snapshots_dir: Path, caplog: pytest.LogCaptureFixture) -> None:
    register_camera(client)
    now = datetime.now(UTC)
    post_event(client, occurred_at=(now - timedelta(days=7, minutes=1)).isoformat())
    post_event(client, occurred_at=(now - timedelta(days=6, hours=23)).isoformat())
    attempts = []

    def flaky_session() -> Session:
        attempts.append(1)
        if len(attempts) == 1:
            raise RuntimeError("database is down")
        return open_session()

    retention_service.run_retention(flaky_session, snapshots_dir, 7, 0, StopAfter(2))

    assert "Event cleanup failed" in caplog.text
    assert len(remaining(client)) == 1


def test_old_snapshots_are_deleted_but_their_events_stay(client: TestClient, snapshots_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(retention_service, "BATCH_SIZE", 2)
    register_camera(client)
    for day in range(1, 6):
        post_event(client, occurred_at=f"2026-12-{day:02d}T00:00:00Z", snapshot=JPEG)
    post_event(client, occurred_at="2026-12-19T10:00:00Z", snapshot=JPEG)
    post_event(client, occurred_at="2026-12-01T00:00:00Z")

    with open_session() as db:
        assert retention_service.delete_snapshots_before(db, snapshots_dir, CUTOFF) == 5

    events = client.get("/api/v1/events", headers=ADMIN).json()["items"]
    assert len(events) == 7
    assert [event["occurred_at"] for event in events if event["snapshot_url"]] == ["2026-12-19T10:00:00Z"]
    assert len(stored_files(snapshots_dir)) == 1


def test_loop_uses_both_periods(client: TestClient, snapshots_dir: Path) -> None:
    register_camera(client)
    now = datetime.now(UTC)
    for days in (1, 8, 91):
        post_event(client, occurred_at=(now - timedelta(days=days)).isoformat(), snapshot=JPEG)

    retention_service.run_retention(open_session, snapshots_dir, 90, 7, StopAfter(1))

    assert len(remaining(client)) == 2
    assert len(stored_files(snapshots_dir)) == 1


def retention_threads() -> list[str]:
    return [thread.name for thread in list_threads() if thread.name == "event-retention"]


@pytest.mark.parametrize(("event_days", "snapshot_days", "expected"), [(0, 0, 0), (7, 0, 1), (0, 7, 1)])
def test_cleanup_runs_with_the_app_unless_disabled(monkeypatch: pytest.MonkeyPatch, event_days: int, snapshot_days: int, expected: int) -> None:
    settings = get_settings().model_copy(update={"event_retention_days": event_days, "snapshot_retention_days": snapshot_days})
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    monkeypatch.setattr("app.main.run_retention", lambda *args: args[-1].wait())

    with TestClient(create_app()):
        assert len(retention_threads()) == expected
    assert retention_threads() == []


@pytest.mark.parametrize(("name", "default"), [("EVENT_RETENTION_DAYS", 90), ("SNAPSHOT_RETENTION_DAYS", 7)])
def test_retention_settings_have_defaults_and_reject_bad_values(monkeypatch: pytest.MonkeyPatch, name: str, default: int) -> None:
    monkeypatch.delenv(name)
    assert getattr(Settings(), name.lower()) == default
    for value in ("-1", "abc", "100000"):
        monkeypatch.setenv(name, value)
        with pytest.raises(ValidationError):
            Settings()
