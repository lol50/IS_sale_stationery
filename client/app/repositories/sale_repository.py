from __future__ import annotations

from datetime import date, datetime, time
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.sale import Sale
from app.repositories.base import BaseRepository


class SaleRepository(BaseRepository[Sale]):
    def __init__(self) -> None:
        super().__init__(Sale)

    def get_by_id(self, session: Session, entity_id: int) -> Sale | None:
        stmt = select(Sale).options(joinedload(Sale.items)).where(Sale.id == entity_id)
        return session.scalars(stmt).unique().first()

    def search(
        self,
        session: Session,
        *,
        store_id: int | None = None,
        employee_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> Sequence[Sale]:
        stmt = select(Sale).options(joinedload(Sale.store), joinedload(Sale.employee))
        if store_id is not None:
            stmt = stmt.where(Sale.store_id == store_id)
        if employee_id is not None:
            stmt = stmt.where(Sale.employee_id == employee_id)
        if date_from is not None:
            stmt = stmt.where(Sale.sale_date >= datetime.combine(date_from, time.min))
        if date_to is not None:
            stmt = stmt.where(Sale.sale_date <= datetime.combine(date_to, time.max))
        stmt = stmt.order_by(Sale.sale_date.desc())
        return session.scalars(stmt).unique().all()
