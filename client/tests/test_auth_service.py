from __future__ import annotations

import pytest

from app.core.security import hash_password
from app.db.session import session_scope
from app.models.enums import UserRole
from app.models.store import Store
from app.models.user import User
from app.services.auth_service import AuthService
from app.services.exceptions import AuthenticationError


def _create_user(store: Store, login: str, password: str, *, is_active: bool = True) -> None:
    with session_scope() as session:
        session.add(
            User(
                full_name="Иванов Иван",
                login=login,
                password_hash=hash_password(password),
                role=UserRole.EMPLOYEE,
                store_id=store.id,
                is_active=is_active,
            )
        )


def test_login_success(store: Store):
    _create_user(store, "ivanov", "secret123")
    user = AuthService().login("ivanov", "secret123")
    assert user.login == "ivanov"
    assert user.role == UserRole.EMPLOYEE


def test_login_wrong_password(store: Store):
    _create_user(store, "ivanov", "secret123")
    with pytest.raises(AuthenticationError):
        AuthService().login("ivanov", "wrong-password")


def test_login_unknown_user():
    with pytest.raises(AuthenticationError):
        AuthService().login("nobody", "whatever")


def test_login_inactive_user(store: Store):
    _create_user(store, "ivanov", "secret123", is_active=False)
    with pytest.raises(AuthenticationError):
        AuthService().login("ivanov", "secret123")


@pytest.mark.no_db
def test_login_requires_non_empty_credentials():
    with pytest.raises(AuthenticationError):
        AuthService().login("", "")
