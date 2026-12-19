from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from app.core.config import get_settings
from app.db.base import Base

BACKEND_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture
def alembic_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_url = f"sqlite:///{tmp_path / 'migration.db'}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    yield config, db_url
    get_settings.cache_clear()


def test_upgrade_creates_all_model_tables_and_downgrade_removes_them(
    alembic_config,
) -> None:
    config, db_url = alembic_config
    command.upgrade(config, "head")

    inspector = inspect(create_engine(db_url))
    assert set(Base.metadata.tables) <= set(inspector.get_table_names())
    for name, table in Base.metadata.tables.items():
        assert {c["name"] for c in inspector.get_columns(name)} == {
            c.name for c in table.columns
        }

    command.downgrade(config, "base")
    assert "cameras" not in inspect(create_engine(db_url)).get_table_names()
