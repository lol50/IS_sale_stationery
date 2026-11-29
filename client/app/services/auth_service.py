"""Authentication service: verifies credentials and returns the current user."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.security import verify_password
from app.db.session import session_scope
from app.models.enums import UserRole
from app.repositories.user_repository import UserRepository
from app.services.exceptions import AuthenticationError


@dataclass(frozen=True)
class CurrentUser:
    """Detached snapshot of the logged-in user, kept alive for the whole session."""

    id: int
    full_name: str
    login: str
    role: UserRole
    store_id: int | None

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN


class AuthService:
    def __init__(self) -> None:
        self._users = UserRepository()

    def login(self, login: str, password: str) -> CurrentUser:
        if not login.strip() or not password:
            raise AuthenticationError("Введите логин и пароль.")

        with session_scope() as session:
            user = self._users.get_by_login(session, login.strip())
            print(user)
            print(verify_password(password, user.password_hash))
            if user is None or not verify_password(password, user.password_hash):
                raise AuthenticationError("Неверный логин или пароль.")
            if not user.is_active:
                raise AuthenticationError("Учётная запись отключена. Обратитесь к администратору.")
            return CurrentUser(
                id=user.id,
                full_name=user.full_name,
                login=user.login,
                role=user.role,
                store_id=user.store_id,
            )
