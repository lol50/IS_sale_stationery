from __future__ import annotations

from typing import Sequence

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload

from app.models.stock import Stock
from app.repositories.base import BaseRepository


class StockRepository(BaseRepository[Stock]):
    def __init__(self) -> None:
        super().__init__(Stock)

    def get_by_store_and_product(
        self, session: Session, store_id: int, product_id: int, *, for_update: bool = False
    ) -> Stock | None:
        stmt = select(Stock).where(Stock.store_id == store_id, Stock.product_id == product_id)
        if for_update:
            stmt = stmt.with_for_update()
        return session.scalars(stmt).first()

    def increase(self, session: Session, store_id: int, product_id: int, quantity: int) -> None:
        stmt = insert(Stock).values(store_id=store_id, product_id=product_id, quantity=quantity)
        session.execute(
            stmt.on_conflict_do_update(
                constraint="uq_stock_store_product",
                set_={"quantity": Stock.quantity + stmt.excluded.quantity},
            )
        )

    def list_by_store(
        self, session: Session, store_id: int, *, text: str | None = None
    ) -> Sequence[Stock]:
        from app.models.product import Product

        stmt = (
            select(Stock)
            .join(Product)
            .options(joinedload(Stock.product), joinedload(Stock.store))
            .where(Stock.store_id == store_id)
        )
        if text:
            stmt = stmt.where(Product.name.ilike(f"%{text}%"))
        stmt = stmt.order_by(Product.name)
        return session.scalars(stmt).unique().all()

    def list_all(self, session: Session) -> Sequence[Stock]:
        return session.scalars(
            select(Stock).options(joinedload(Stock.product), joinedload(Stock.store))
        ).unique().all()
