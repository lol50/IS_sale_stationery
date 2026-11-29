from __future__ import annotations

from typing import Sequence

from app.db.session import session_scope
from app.models.stock import Stock
from app.repositories.stock_repository import StockRepository
from app.services.auth_service import CurrentUser
from app.services.exceptions import PermissionDeniedError, ValidationError


class StockService:
    def __init__(self) -> None:
        self._stocks = StockRepository()

    def list_stocks(
        self, actor: CurrentUser, *, store_id: int | None = None, text: str | None = None
    ) -> Sequence[Stock]:
        effective_store_id = store_id
        if not actor.is_admin:
            if store_id is not None and store_id != actor.store_id:
                raise PermissionDeniedError("Доступны остатки только своего магазина.")
            effective_store_id = actor.store_id

        with session_scope() as session:
            if effective_store_id is None:
                if not actor.is_admin:
                    raise ValidationError("Сотрудник не привязан к магазину.")
                stocks = self._stocks.list_all(session)
                if text:
                    stocks = [s for s in stocks if text.lower() in s.product.name.lower()]
            else:
                stocks = self._stocks.list_by_store(session, effective_store_id, text=text)
            session.expunge_all()
            return stocks
