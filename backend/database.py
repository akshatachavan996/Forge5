"""SQLite + SQLAlchemy session and initialization management."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.config import get_db_path


class Base(DeclarativeBase):
    """Base SQLAlchemy declarative class."""


_ENGINE_CACHE: dict[Path, tuple[Engine, sessionmaker[Session]]] = {}


def _configure_sqlite_pragma(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA foreign_keys=ON;")
    cursor.close()


def get_engine(db_path: Path | None = None) -> Engine:
    """Create or return the cached SQLAlchemy engine for db_path."""
    target = (db_path or get_db_path()).resolve()
    if target not in _ENGINE_CACHE:
        target.parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(
            f"sqlite:///{target.as_posix()}",
            connect_args={"check_same_thread": False},
            future=True,
        )
        event.listen(engine, "connect", _configure_sqlite_pragma)
        factory = sessionmaker(
            bind=engine,
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
            class_=Session,
        )
        _ENGINE_CACHE[target] = (engine, factory)
    return _ENGINE_CACHE[target][0]


def get_session_factory(db_path: Path | None = None) -> sessionmaker[Session]:
    """Return the sessionmaker bound to db_path."""
    target = (db_path or get_db_path()).resolve()
    if target not in _ENGINE_CACHE:
        get_engine(target)
    return _ENGINE_CACHE[target][1]


def init_db(db_path: Path | None = None) -> Path:
    """Initialize SQLite database file and create all tables if absent."""
    from backend import models  # noqa: F401 - register ORM models on Base

    target = (db_path or get_db_path()).resolve()
    engine = get_engine(target)
    Base.metadata.create_all(bind=engine)
    return target


@contextmanager
def session_scope(db_path: Path | None = None) -> Iterator[Session]:
    """Provide a transactional SQLAlchemy session scope."""
    factory = get_session_factory(db_path)
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def check_db_health(db_path: Path | None = None) -> bool:
    """Verify SQLite connectivity via SELECT 1."""
    engine = get_engine(db_path)
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return True


def dispose_engine(db_path: Path | None = None) -> None:
    """Dispose cached SQLAlchemy engine handles (important for temp DB cleanup on Windows)."""
    target = (db_path or get_db_path()).resolve()
    entry = _ENGINE_CACHE.pop(target, None)
    if entry is not None:
        entry[0].dispose()
