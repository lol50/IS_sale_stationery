"""Business-level exceptions raised by the service layer.

The UI layer catches ``AppError`` and shows its message in a QMessageBox
instead of letting a raw traceback reach the user.
"""

from __future__ import annotations


class AppError(Exception):
    """Base class for all business errors that the UI should show to the user."""


class ValidationError(AppError):
    """Raised when user input fails a business validation rule."""


class NotFoundError(AppError):
    """Raised when a referenced entity does not exist."""


class DuplicateError(AppError):
    """Raised when a uniqueness constraint would be violated (SKU, login, ...)."""


class InsufficientStockError(AppError):
    """Raised when a sale would take more units than are available in stock."""

    def __init__(self, product_name: str, available: int, requested: int) -> None:
        self.product_name = product_name
        self.available = available
        self.requested = requested
        super().__init__(
            f"Недостаточно товара «{product_name}» на складе.\n"
            f"Доступно: {available} шт.\nЗапрошено: {requested} шт."
        )


class AuthenticationError(AppError):
    """Raised when login/password are invalid or the account is inactive."""


class PermissionDeniedError(AppError):
    """Raised when the current user's role does not allow an operation."""


def describe_error(exc: Exception) -> str:
    """Turns any exception the UI might catch into a message safe to show the user.

    Business errors (``AppError``) already carry a human-readable message.
    Anything else (a dropped connection, a constraint violation that slipped
    past service-level validation, ...) is reported generically instead of
    leaking a SQL/traceback string to the user.
    """
    if isinstance(exc, AppError):
        return str(exc)

    from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError, TimeoutError

    if isinstance(exc, (OperationalError, TimeoutError)) or (
        isinstance(exc, DBAPIError) and exc.connection_invalidated
    ):
        return "Не удалось подключиться к базе данных PostgreSQL. Проверьте соединение и повторите попытку."
    if isinstance(exc, IntegrityError):
        return "Операция нарушает ограничения целостности данных."
    return "Не удалось выполнить операцию с базой данных."
