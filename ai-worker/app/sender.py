import logging
import queue
import threading
from datetime import datetime
from typing import Protocol

from app.models import BackendError, MotionEvent

logger = logging.getLogger(__name__)


class EventClient(Protocol):
    def create_event(
        self, camera_id: str, occurred_at: datetime, snapshot: bytes | None
    ) -> None: ...


class EventSender:
    """Sends events to the Backend from its own thread, so a slow Backend never stalls frame reading."""

    def __init__(
        self,
        client: EventClient,
        *,
        retries: int = 2,
        retry_delay_seconds: float = 1.0,
        queue_size: int = 50,
    ) -> None:
        self._client = client
        self._retries = retries
        self._retry_delay = retry_delay_seconds
        self._queue: queue.Queue[MotionEvent] = queue.Queue(maxsize=queue_size)
        self._stopping = threading.Event()
        # A daemon thread, so a Backend that hangs cannot keep the process from exiting.
        self._thread = threading.Thread(
            target=self._run, name="event-sender", daemon=True
        )

    def start(self) -> None:
        self._thread.start()

    def stop(self, timeout_seconds: float = 10.0) -> None:
        """Send what is queued, then stop. Retries still happen, but without the pause between them."""
        self._stopping.set()
        self._thread.join(timeout_seconds)

    def submit(self, event: MotionEvent) -> bool:
        try:
            self._queue.put_nowait(event)
        except queue.Full:
            logger.warning(
                "Event queue is full, dropping an event of camera %s", event.camera_id
            )
            return False
        return True

    def _run(self) -> None:
        while True:
            try:
                event = self._queue.get(timeout=0.2)
            except queue.Empty:
                if self._stopping.is_set():
                    return
                continue
            self._deliver(event)

    def _deliver(self, event: MotionEvent) -> None:
        attempts = 1 + self._retries
        for attempt in range(1, attempts + 1):
            try:
                self._client.create_event(
                    event.camera_id, event.occurred_at, event.snapshot
                )
            except BackendError as exc:
                if not exc.retryable or attempt == attempts:
                    logger.error(
                        "Dropped an event of camera %s: %s", event.camera_id, exc
                    )
                    return
                logger.warning(
                    "Sending an event of camera %s failed (%s), retrying",
                    event.camera_id,
                    exc,
                )
                self._stopping.wait(self._retry_delay)
            except Exception:
                logger.exception(
                    "Dropped an event of camera %s after an unexpected error",
                    event.camera_id,
                )
                return
            else:
                logger.info("Event of camera %s sent", event.camera_id)
                return
