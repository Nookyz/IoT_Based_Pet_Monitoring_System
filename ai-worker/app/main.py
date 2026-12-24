"""Entry point: python -m app.main"""

import logging
import os
import signal
import sys
import threading

from app.backend_client import BackendClient
from app.camera_worker import CameraWorker
from app.cat_detector import CatDetector
from app.config import CatConfig, ConfigError, DetectorConfig, WorkerConfig
from app.models import CameraInfo
from app.sender import EventSender
from app.supervisor import Supervisor

logger = logging.getLogger("app.main")


def main() -> int:
    try:
        worker_config = WorkerConfig.from_env(os.environ)
        detector_config = DetectorConfig.from_env(os.environ)
        cat_config = CatConfig.from_env(os.environ)
        cat_detector = CatDetector(cat_config) if cat_config.enabled else None
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    logging.basicConfig(
        level=worker_config.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    # httpx logs every request at INFO, which would repeat the camera list poll forever.
    logging.getLogger("httpx").setLevel(logging.WARNING)

    client = BackendClient(worker_config.backend_url, worker_config.internal_token)
    sender = EventSender(client)

    def create_worker(camera: CameraInfo) -> CameraWorker:
        return CameraWorker(
            camera,
            worker_config,
            detector_config,
            sender,
            cat_finder=cat_detector,
            cat_config=cat_config,
        )

    supervisor = Supervisor(client, create_worker, worker_config.camera_refresh_seconds)
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())

    sender.start()
    logger.info(
        "AI worker started, backend %s, cat detection %s",
        worker_config.backend_url,
        "on" if cat_config.enabled else "off",
    )
    try:
        supervisor.run(stop)
    finally:
        supervisor.shutdown()
        sender.stop()
        client.close()
    logger.info("AI worker stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
