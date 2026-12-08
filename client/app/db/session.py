"""Single SQLAlchemy engine/session factory used across the whole client.

The engine is created lazily: the desktop client calls ``configure_engine``
with the settings from the encrypted connection profile before the first
query; developer tooling (seed, tests) that never calls it falls back to the
settings from ``.env``.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import CONNECT_TIMEOUT_SECONDS, DatabaseSettings, get_database_settings

SessionFactory = sessionmaker(autoflush=False, expire_on_commit=False, future=True)

_engine: Engine | None = None


def configure_engine(settings: DatabaseSettings) -> Engine:
    """(Re)creates the application-wide engine for the given connection settings."""
    global _engine
    if _engine is not None:
        _engine.dispose()
    _engine = create_engine(
        settings.url, pool_pre_ping=True, connect_args={"connect_timeout": CONNECT_TIMEOUT_SECONDS}
    )
    SessionFactory.configure(bind=_engine)
    return _engine


def get_engine() -> Engine:
    if _engine is None:
        return configure_engine(get_database_settings())
    return _engine


@contextmanager
def session_scope() -> Iterator[Session]:
    """Provide a transactional session: commits on success, rolls back on error."""
    get_engine()
    session = SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
