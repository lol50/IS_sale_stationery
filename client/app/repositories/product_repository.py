from __future__ import annotations

from typing import Sequence

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.product import Product
from app.repositories.base import BaseRepository


class ProductRepository(BaseRepository[Product]):
    def __init__(self) -> None:
        super().__init__(Product)

    def get_by_sku(self, session: Session, sku: str) -> Product | None:
        return session.scalars(select(Product).where(Product.sku == sku)).first()

    def list_all(self, session: Session) -> Sequence[Product]:
        return session.scalars(
            select(Product).options(joinedload(Product.category)).order_by(Product.name)
        ).all()

    def search(
        self,
        session: Session,
        *,
        text: str | None = None,
        category_id: int | None = None,
        only_active: bool = False,
    ) -> Sequence[Product]:
        stmt = select(Product).options(joinedload(Product.category))
        if text:
            like = f"%{text}%"
            stmt = stmt.where(or_(Product.name.ilike(like), Product.sku.ilike(like)))
        if category_id is not None:
            stmt = stmt.where(Product.category_id == category_id)
        if only_active:
            stmt = stmt.where(Product.is_active.is_(True))
        stmt = stmt.order_by(Product.name)
        return session.scalars(stmt).all()
