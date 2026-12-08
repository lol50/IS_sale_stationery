"""Checks that the database is reachable with the given connection settings."""

from __future__ import annotations

from sqlalchemy import create_engine, pool, text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError

from app.core.config import CONNECT_TIMEOUT_SECONDS, DatabaseSettings
from app.services.exceptions import AppError


class ConnectionCheckError(AppError):
    """Raised when the database cannot be used with the given settings."""


# Substrings of libpq/PostgreSQL messages (English and Russian server locales).
_AUTH_MARKERS = ("password authentication failed", "проверку подлинности", "no password supplied")
_NO_DATABASE_MARKERS = ("does not exist", "не существует")
_UNREACHABLE_MARKERS = (
    "could not connect",
    "connection refused",
    "could not translate host name",
    "timeout expired",
    "connection timed out",
)


def _describe(exc: SQLAlchemyError) -> str:
    message = str(exc.orig if isinstance(exc, DBAPIError) else exc).lower()
    if any(marker in message for marker in _AUTH_MARKERS):
        return "Неверный пользователь или пароль базы данных."
    if any(marker in message for marker in _NO_DATABASE_MARKERS):
        return "База данных с указанным именем не найдена на сервере."
    if any(marker in message for marker in _UNREACHABLE_MARKERS):
        return "Сервер базы данных недоступен. Проверьте адрес сервера и порт."
    return "Не удалось подключиться к базе данных. Проверьте параметры подключения."


def check_connection(settings: DatabaseSettings) -> None:
    """Opens a throw-away connection and verifies the schema has been created.

    Raises ``ConnectionCheckError`` with a user-facing message; the original
    driver error (which may contain host names, etc.) is never shown.
    """
    engine = create_engine(
        settings.url,
        poolclass=pool.NullPool,
        connect_args={"connect_timeout": CONNECT_TIMEOUT_SECONDS},
    )
    try:
        with engine.connect() as conn:
            schema_ready = conn.execute(text(
                "SELECT to_regclass('public.users') IS NOT NULL "
                "AND to_regclass('public.audit_log') IS NOT NULL"
            )).scalar()
    except SQLAlchemyError as exc:
        raise ConnectionCheckError(_describe(exc)) from None
    finally:
        engine.dispose()
    if not schema_ready:
        raise ConnectionCheckError(
            "Подключение установлено, но база данных не инициализирована.\n"
            "Администратору необходимо применить миграции (alembic upgrade head)."
        )
