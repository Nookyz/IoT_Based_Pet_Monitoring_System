import threading

from app.models import BackendError, CameraInfo
from app.supervisor import Supervisor


def camera(camera_id: str, url: str | None = None) -> CameraInfo:
    return CameraInfo(camera_id, url or f"rtsp://mediamtx:8554/{camera_id}")


class FakeClient:
    def __init__(self, *cameras: CameraInfo) -> None:
        self.cameras = list(cameras)
        self.error: BackendError | None = None

    def list_cameras(self) -> list[CameraInfo]:
        if self.error is not None:
            raise self.error
        return list(self.cameras)


class FakeWorker:
    def __init__(self, camera: CameraInfo) -> None:
        self.camera = camera
        self.started = False
        self.stopped = False
        self.joined = False

    def start(self) -> None:
        self.started = True

    def stop(self) -> None:
        self.stopped = True

    def join(self, timeout: float | None = None) -> None:
        self.joined = True

    def is_alive(self) -> bool:
        return self.started and not self.stopped


def make_supervisor(client: FakeClient) -> tuple[Supervisor, list[FakeWorker]]:
    created: list[FakeWorker] = []

    def create_worker(info: CameraInfo) -> FakeWorker:
        worker = FakeWorker(info)
        created.append(worker)
        return worker

    return Supervisor(client, create_worker, refresh_seconds=60), created


def test_a_worker_is_started_for_every_camera() -> None:
    supervisor, created = make_supervisor(FakeClient(camera("cam-a"), camera("cam-b")))

    supervisor.refresh()

    assert [worker.camera.id for worker in created] == ["cam-a", "cam-b"]
    assert all(worker.started for worker in created)


def test_a_known_camera_is_not_started_twice() -> None:
    supervisor, created = make_supervisor(FakeClient(camera("cam-a")))

    supervisor.refresh()
    supervisor.refresh()

    assert len(created) == 1


def test_a_removed_camera_gets_its_worker_stopped() -> None:
    client = FakeClient(camera("cam-a"), camera("cam-b"))
    supervisor, created = make_supervisor(client)
    supervisor.refresh()

    client.cameras = [camera("cam-b")]
    supervisor.refresh()

    assert created[0].stopped
    assert not created[1].stopped


def test_a_new_camera_appears_while_running() -> None:
    client = FakeClient(camera("cam-a"))
    supervisor, created = make_supervisor(client)
    supervisor.refresh()

    client.cameras = [camera("cam-a"), camera("cam-b")]
    supervisor.refresh()

    assert [worker.camera.id for worker in created] == ["cam-a", "cam-b"]


def test_a_changed_address_restarts_the_worker() -> None:
    client = FakeClient(camera("cam-a", "rtsp://one/cam-a"))
    supervisor, created = make_supervisor(client)
    supervisor.refresh()

    client.cameras = [camera("cam-a", "rtsp://two/cam-a")]
    supervisor.refresh()

    assert created[0].stopped
    assert created[1].started and created[1].camera.rtsp_url == "rtsp://two/cam-a"


def test_a_backend_failure_keeps_the_running_workers() -> None:
    client = FakeClient(camera("cam-a"))
    supervisor, created = make_supervisor(client)
    supervisor.refresh()

    client.error = BackendError("down", 503)
    supervisor.refresh()

    assert len(created) == 1
    assert not created[0].stopped


def test_shutdown_stops_and_joins_everything() -> None:
    client = FakeClient(camera("cam-a"), camera("cam-b"))
    supervisor, created = make_supervisor(client)
    supervisor.refresh()
    client.cameras = [camera("cam-b")]
    supervisor.refresh()  # cam-a is now retired

    supervisor.shutdown()

    assert all(worker.stopped and worker.joined for worker in created)


def test_run_refreshes_until_stopped() -> None:
    client = FakeClient(camera("cam-a"))
    supervisor, created = make_supervisor(client)
    stop = threading.Event()
    stop.set()

    supervisor.run(stop)

    assert created == []  # stopped before the first round
