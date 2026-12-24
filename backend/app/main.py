import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Event as StopSignal
from threading import Thread

from fastapi import FastAPI
from sqlalchemy.orm import Session

from app.api.router import api_router
from app.core.config import get_settings
from app.db.session import get_engine
from app.services.retention_service import run_retention

# Longest wait for a cleanup batch in progress when the server stops.
_STOP_TIMEOUT_SECONDS = 5


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Run the event cleanup in a background thread while the application is up."""
    settings = get_settings()
    if settings.event_retention_days == 0 and settings.snapshot_retention_days == 0:
        yield
        return
    stop = StopSignal()
    thread = Thread(
        target=run_retention,
        args=(
            lambda: Session(get_engine()),
            Path(settings.snapshots_dir),
            settings.event_retention_days,
            settings.snapshot_retention_days,
            stop,
        ),
        name="event-retention",
        daemon=True,
    )
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join(_STOP_TIMEOUT_SECONDS)


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    app = FastAPI(title="PetWatcher Backend", version="0.1.0", lifespan=lifespan)
    app.include_router(api_router)
    return app


app = create_app()
