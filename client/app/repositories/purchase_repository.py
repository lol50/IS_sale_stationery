from __future__ import annotations

from datetime import date, datetime, time
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.purchase import Purchase
from app.repositories.base import BaseRepository


class PurchaseRepository(BaseRepository[Purchase]):
    def __init__(self) -> None:
        super().__init__(Purchase)

    def get_by_id(self, session: Session, entity_id: int) -> Purchase | None:
        stmt = (
            select(Purchase)
            .options(joinedload(Purchase.items))
            .where(Purchase.id == entity_id)
        )
        return session.scalars(stmt).unique().first()

    def search(
        self,
        session: Session,
        *,
        store_id: int | None = None,
        supplier_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> Sequence[Purchase]:
        stmt = select(Purchase).options(
            joinedload(Purchase.store),
            joinedload(Purchase.supplier),
            joinedload(Purchase.employee),
        )
        if store_id is not None:
            stmt = stmt.where(Purchase.store_id == store_id)
        if supplier_id is not None:
            stmt = stmt.where(Purchase.supplier_id == supplier_id)
        if date_from is not None:
            stmt = stmt.where(Purchase.purchase_date >= datetime.combine(date_from, time.min))
        if date_to is not None:
            stmt = stmt.where(Purchase.purchase_date <= datetime.combine(date_to, time.max))
        stmt = stmt.order_by(Purchase.purchase_date.desc())
        return session.scalars(stmt).unique().all()
