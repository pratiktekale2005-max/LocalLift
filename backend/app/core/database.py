from collections.abc import Generator
import logging

from fastapi import HTTPException, status
from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base declarative class for all SQLAlchemy 2.x ORM models."""


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None
_current_url: str | None = None


def normalize_database_url(database_url: str) -> str:
    """Normalize provider postgres:// or postgresql:// URLs to psycopg3 driver syntax."""
    if database_url.startswith("postgres://"):
        return "postgresql+psycopg://" + database_url[len("postgres://"):]
    if database_url.startswith("postgresql://"):
        return "postgresql+psycopg://" + database_url[len("postgresql://"):]
    return database_url


def configure_database(database_url: str | None) -> Engine | None:
    """Create or reconfigure the global SQLAlchemy engine."""
    global _engine, _session_factory, _current_url
    if not database_url:
        _engine = None
        _session_factory = None
        _current_url = None
        return None

    normalized_url = normalize_database_url(database_url)
    connect_args: dict[str, object] = {}
    engine_kwargs: dict[str, object] = {
        "pool_pre_ping": True,
        "future": True,
    }
    if normalized_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    elif normalized_url.startswith("postgresql"):
        connect_args["connect_timeout"] = 10
        engine_kwargs["pool_size"] = 5
        engine_kwargs["max_overflow"] = 10
        engine_kwargs["pool_recycle"] = 1800
        engine_kwargs["pool_timeout"] = 30

    engine = create_engine(
        normalized_url,
        connect_args=connect_args,
        **engine_kwargs,
    )

    if normalized_url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    _engine = engine
    _session_factory = sessionmaker(
        bind=_engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )
    _current_url = normalized_url
    return _engine


def get_engine() -> Engine | None:
    """Lazily initialize the database engine only when DATABASE_URL is configured."""
    settings = get_settings()
    if not settings.DATABASE_URL:
        return None
    normalized_url = normalize_database_url(settings.DATABASE_URL)
    if _engine is None or _current_url != normalized_url:
        return configure_database(normalized_url)
    return _engine


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a transactional SQLAlchemy session."""
    if get_engine() is None or _session_factory is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "DATABASE_NOT_CONFIGURED",
                "message": "Database is not configured. Set DATABASE_URL in backend/.env.",
            },
        )
    db = _session_factory()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def check_database_health() -> dict[str, str]:
    """Safely check database connectivity without exposing credentials or stack traces."""
    engine = get_engine()
    if engine is None:
        return {"status": "not_configured", "message": "DATABASE_URL is not set yet."}
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "connected", "message": "Database connection healthy."}
    except Exception as exc:  # noqa: BLE001
        logger.warning("Database health check failed: %s", exc.__class__.__name__)
        return {"status": "unreachable", "message": "Database is currently unreachable."}
