from datetime import UTC, datetime

from app.models import BackendError, CameraEvent
from app.sender import EventSender

WHEN = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)


def event(camera_id: str = "cam-a") -> CameraEvent:
    return CameraEvent(camera_id, "cat", WHEN, b"\xff\xd8\xff")


class FakeClient:
    """Fails with the given errors one after another, then succeeds."""

    def __init__(self, errors: list[Exception] | None = None) -> None:
        self.errors = list(errors or [])
        self.calls: list[tuple[str, str, datetime, bytes | None]] = []

    def create_event(self, camera_id: str, event_type: str, occurred_at: datetime, snapshot: bytes | None) -> None:
        self.calls.append((camera_id, event_type, occurred_at, snapshot))
        if self.errors:
            raise self.errors.pop(0)


def run(client: FakeClient, *events: CameraEvent, retries: int = 2) -> None:
    sender = EventSender(client, retries=retries, retry_delay_seconds=0)
    sender.start()
    for item in events:
        assert sender.submit(item)
    sender.stop()


def test_an_event_is_sent_with_its_data() -> None:
    client = FakeClient()

    run(client, event("cam-a"))

    assert client.calls == [("cam-a", "cat", WHEN, b"\xff\xd8\xff")]


def test_events_are_sent_in_order() -> None:
    client = FakeClient()

    run(client, event("cam-a"), event("cam-b"), event("cam-c"))

    assert [call[0] for call in client.calls] == ["cam-a", "cam-b", "cam-c"]


def test_a_server_error_is_retried() -> None:
    client = FakeClient([BackendError("down", 503), BackendError("down")])

    run(client, event())

    assert len(client.calls) == 3


def test_a_refusal_is_not_retried() -> None:
    client = FakeClient([BackendError("unknown camera", 404)])

    run(client, event())

    assert len(client.calls) == 1


def test_an_event_is_dropped_after_the_retries_and_the_next_one_still_goes() -> None:
    client = FakeClient([BackendError("down", 503)] * 3)

    run(client, event("cam-a"), event("cam-b"))

    assert [call[0] for call in client.calls] == ["cam-a", "cam-a", "cam-a", "cam-b"]


def test_an_unexpected_error_does_not_kill_the_sender() -> None:
    client = FakeClient([RuntimeError("bug")])

    run(client, event("cam-a"), event("cam-b"))

    assert [call[0] for call in client.calls] == ["cam-a", "cam-b"]


def test_a_full_queue_drops_new_events() -> None:
    sender = EventSender(FakeClient(), queue_size=1)

    assert sender.submit(event())
    assert not sender.submit(event())
