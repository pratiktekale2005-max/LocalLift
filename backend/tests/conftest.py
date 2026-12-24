from collections.abc import Generator
from pathlib import Path
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import configure_database, get_engine
from app.core.rate_limit import auth_rate_limiter
from app.main import app
from app.scripts.seed_categories import seed_business_categories


@pytest.fixture()
def test_db_path(tmp_path: Path) -> Path:
    return tmp_path / "locallift_test.db"


@pytest.fixture()
def client(test_db_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    db_url = f"sqlite:///{test_db_path.as_posix()}"
    upload_dir = tmp_path / "uploads"

    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-with-sufficient-entropy-for-pytest-only-12345")
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("AUTH_RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("AUTH_RATE_LIMIT_PER_MINUTE", "25")

    get_settings.cache_clear()
    auth_rate_limiter.reset()

    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    engine = configure_database(db_url)
    assert engine is not None
    with Session(engine) as session:
        seed_business_categories(session)

    with TestClient(app) as test_client:
        yield test_client

    engine.dispose()
    configure_database(None)
    get_settings.cache_clear()
    auth_rate_limiter.reset()


@pytest.fixture()
def db_session(client: TestClient) -> Generator[Session, None, None]:
    engine = get_engine()
    assert engine is not None
    with Session(engine) as session:
        yield session
