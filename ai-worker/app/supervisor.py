import logging
import threading
import time
from collections.abc import Callable
from typing import Protocol

from app.models import BackendError, CameraInfo

logger = logging.getLogger(__name__)


class CameraList(Protocol):
    def list_cameras(self) -> list[CameraInfo]: ...


class Worker(Protocol):
    camera: CameraInfo

    def start(self) -> None: ...

    def stop(self) -> None: ...

    def join(self, timeout: float | None = None) -> None: ...

    def is_alive(self) -> bool: ...


class Supervisor:
    """Keeps one worker per camera the Backend knows about."""

    def __init__(
        self,
        client: CameraList,
        create_worker: Callable[[CameraInfo], Worker],
        refresh_seconds: float,
    ) -> None:
        self._client = client
        self._create_worker = create_worker
        self._refresh_seconds = refresh_seconds
        self._workers: dict[str, Worker] = {}
        # Workers that were told to stop but may still be finishing their last read.
        self._retired: list[Worker] = []

    def refresh(self) -> None:
        """Compare the Backend's cameras with the running workers. If the Backend is down, keep what runs."""
        try:
            cameras = {camera.id: camera for camera in self._client.list_cameras()}
        except BackendError as exc:
            logger.warning(
                "Could not get the camera list, keeping the current workers: %s", exc
            )
            return

        self._retired = [worker for worker in self._retired if worker.is_alive()]
        for camera_id, worker in list(self._workers.items()):
            wanted = cameras.get(camera_id)
            if wanted is None or wanted.rtsp_url != worker.camera.rtsp_url:
                logger.info("Camera %s: stopping its worker", camera_id)
                worker.stop()
                self._retired.append(worker)
                del self._workers[camera_id]
        for camera_id, camera in cameras.items():
            if camera_id not in self._workers:
                logger.info("Camera %s: starting a worker", camera_id)
                worker = self._create_worker(camera)
                worker.start()
                self._workers[camera_id] = worker

    def run(self, stop: threading.Event) -> None:
        while not stop.is_set():
            self.refresh()
            stop.wait(self._refresh_seconds)

    def shutdown(self, timeout_seconds: float = 15.0) -> None:
        """Stop every worker and wait for them together, not one after another."""
        workers = [*self._workers.values(), *self._retired]
        for worker in workers:
            worker.stop()
        deadline = time.monotonic() + timeout_seconds
        for worker in workers:
            worker.join(max(0.1, deadline - time.monotonic()))
        self._workers.clear()
        self._retired.clear()
