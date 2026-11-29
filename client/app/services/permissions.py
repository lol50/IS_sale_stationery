"""Small role-check helper shared by services that expose admin-only actions."""

from __future__ import annotations

from app.services.auth_service import CurrentUser
from app.services.exceptions import PermissionDeniedError


def ensure_admin(actor: CurrentUser) -> None:
    if not actor.is_admin:
        raise PermissionDeniedError("Операция доступна только администратору.")
