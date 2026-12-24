import os

# Settings are read when the app module is imported, so set them first.
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("ADMIN_TOKEN", "test-admin-token-0123456789")
os.environ.setdefault("INTERNAL_TOKEN", "test-internal-token-0123456789")
os.environ.setdefault("STREAM_PUBLIC_BASE", "http://media.test:8889")
os.environ.setdefault("RTSP_INTERNAL_BASE", "rtsp://mediamtx:8554")
# The background cleanup would use the real engine, not the database of a test.
os.environ["EVENT_RETENTION_DAYS"] = "0"
os.environ["SNAPSHOT_RETENTION_DAYS"] = "0"

from collections.abc import Iterator  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core.config import Settings, get_settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402

ADMIN = {"Authorization": f"Bearer {os.environ['ADMIN_TOKEN']}"}
INTERNAL = {"Authorization": f"Bearer {os.environ['INTERNAL_TOKEN']}"}


@pytest.fixture
def snapshots_dir(tmp_path: Path) -> Path:
    # Not created here: the application creates it on the first snapshot.
    return tmp_path / "snapshots"


@pytest.fixture
def client(snapshots_dir: Path) -> Iterator[TestClient]:
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db() -> Iterator:
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    def override_get_settings() -> Settings:
        return get_settings().model_copy(update={"snapshots_dir": str(snapshots_dir)})

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()
