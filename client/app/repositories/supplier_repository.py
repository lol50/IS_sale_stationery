from __future__ import annotations

from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.supplier import Supplier
from app.repositories.base import BaseRepository


class SupplierRepository(BaseRepository[Supplier]):
    def __init__(self) -> None:
        super().__init__(Supplier)

    def list_all(self, session: Session) -> Sequence[Supplier]:
        return session.scalars(select(Supplier).order_by(Supplier.name)).all()
