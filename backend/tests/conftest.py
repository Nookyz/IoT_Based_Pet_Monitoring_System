import os

# Settings are read when the app module is imported, so set them first.
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("ADMIN_TOKEN", "test-admin-token-0123456789")
os.environ.setdefault("INTERNAL_TOKEN", "test-internal-token-0123456789")
os.environ.setdefault("STREAM_PUBLIC_BASE", "http://media.test:8889")
os.environ.setdefault("RTSP_INTERNAL_BASE", "rtsp://mediamtx:8554")

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402

ADMIN = {"Authorization": f"Bearer {os.environ['ADMIN_TOKEN']}"}
INTERNAL = {"Authorization": f"Bearer {os.environ['INTERNAL_TOKEN']}"}


@pytest.fixture
def client() -> Iterator[TestClient]:
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db() -> Iterator:
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()
