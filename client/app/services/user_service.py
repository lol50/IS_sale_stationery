from __future__ import annotations

from typing import Sequence

from app.core.security import hash_password
from app.db.session import session_scope
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.store_repository import StoreRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import CurrentUser
from app.services.exceptions import DuplicateError, NotFoundError, ValidationError
from app.services.permissions import ensure_admin


def _validate_store_for_role(role: UserRole, store_id: int | None) -> None:
    if role == UserRole.EMPLOYEE and store_id is None:
        raise ValidationError("Для сотрудника необходимо выбрать магазин.")


class UserService:
    def __init__(self) -> None:
        self._users = UserRepository()
        self._stores = StoreRepository()

    def list_users(self) -> Sequence[User]:
        with session_scope() as session:
            users = self._users.list_all(session)
            session.expunge_all()
            return users

    def create(
        self,
        actor: CurrentUser,
        full_name: str,
        login: str,
        password: str,
        role: UserRole,
        store_id: int | None,
    ) -> User:
        ensure_admin(actor)
        full_name, login = full_name.strip(), login.strip()
        if not full_name:
            raise ValidationError("Укажите ФИО сотрудника.")
        if not login:
            raise ValidationError("Логин не может быть пустым.")
        if not password:
            raise ValidationError("Пароль не может быть пустым.")
        _validate_store_for_role(role, store_id)
        with session_scope() as session:
            if self._users.get_by_login(session, login) is not None:
                raise DuplicateError(f"Логин «{login}» уже занят.")
            if store_id is not None and self._stores.get_by_id(session, store_id) is None:
                raise NotFoundError("Выбранный магазин не найден.")
            user = self._users.add(
                session,
                User(
                    full_name=full_name,
                    login=login,
                    password_hash=hash_password(password),
                    role=role,
                    store_id=store_id,
                    is_active=True,
                ),
            )
            session.expunge(user)
            return user

    def update(
        self,
        actor: CurrentUser,
        user_id: int,
        full_name: str,
        role: UserRole,
        store_id: int | None,
        new_password: str | None = None,
    ) -> User:
        ensure_admin(actor)
        full_name = full_name.strip()
        if not full_name:
            raise ValidationError("Укажите ФИО сотрудника.")
        _validate_store_for_role(role, store_id)
        with session_scope() as session:
            user = self._users.get_by_id(session, user_id)
            if user is None:
                raise NotFoundError("Пользователь не найден.")
            if store_id is not None and self._stores.get_by_id(session, store_id) is None:
                raise NotFoundError("Выбранный магазин не найден.")
            user.full_name = full_name
            user.role = role
            user.store_id = store_id
            if new_password:
                user.password_hash = hash_password(new_password)
            session.flush()
            session.expunge(user)
            return user

    def set_active(self, actor: CurrentUser, user_id: int, is_active: bool) -> None:
        ensure_admin(actor)
        if actor.id == user_id and not is_active:
            raise ValidationError("Нельзя деактивировать собственную учётную запись.")
        with session_scope() as session:
            user = self._users.get_by_id(session, user_id)
            if user is None:
                raise NotFoundError("Пользователь не найден.")
            user.is_active = is_active

    def delete(self, actor: CurrentUser, user_id: int) -> None:
        """Deactivates the user; sales/purchases history references the account."""
        self.set_active(actor, user_id, False)
