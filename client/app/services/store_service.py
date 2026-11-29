from __future__ import annotations

from typing import Sequence

from app.db.session import session_scope
from app.models.store import Store
from app.repositories.stock_repository import StockRepository
from app.repositories.store_repository import StoreRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import CurrentUser
from app.services.exceptions import NotFoundError, ValidationError
from app.services.permissions import ensure_admin


class StoreService:
    def __init__(self) -> None:
        self._stores = StoreRepository()
        self._users = UserRepository()
        self._stocks = StockRepository()

    def list_stores(self, *, only_active: bool = False) -> Sequence[Store]:
        with session_scope() as session:
            stores = self._stores.list_all(session)
            if only_active:
                stores = [s for s in stores if s.is_active]
            session.expunge_all()
            return stores

    def create(self, actor: CurrentUser, name: str, address: str) -> Store:
        ensure_admin(actor)
        name, address = name.strip(), address.strip()
        if not name:
            raise ValidationError("Название магазина не может быть пустым.")
        if not address:
            raise ValidationError("Адрес магазина не может быть пустым.")
        with session_scope() as session:
            store = self._stores.add(session, Store(name=name, address=address, is_active=True))
            session.expunge(store)
            return store

    def update(self, actor: CurrentUser, store_id: int, name: str, address: str) -> Store:
        ensure_admin(actor)
        name, address = name.strip(), address.strip()
        if not name:
            raise ValidationError("Название магазина не может быть пустым.")
        if not address:
            raise ValidationError("Адрес магазина не может быть пустым.")
        with session_scope() as session:
            store = self._stores.get_by_id(session, store_id)
            if store is None:
                raise NotFoundError("Магазин не найден.")
            store.name = name
            store.address = address
            session.flush()
            session.expunge(store)
            return store

    def set_active(self, actor: CurrentUser, store_id: int, is_active: bool) -> None:
        ensure_admin(actor)
        with session_scope() as session:
            store = self._stores.get_by_id(session, store_id)
            if store is None:
                raise NotFoundError("Магазин не найден.")
            store.is_active = is_active

    def delete(self, actor: CurrentUser, store_id: int) -> None:
        """Deactivates the store instead of a hard delete, preserving sales/purchase history."""
        self.set_active(actor, store_id, False)
