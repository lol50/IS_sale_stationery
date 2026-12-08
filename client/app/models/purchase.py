from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.product import Product
    from app.models.store import Store
    from app.models.supplier import Supplier
    from app.models.user import User


class Purchase(Base):
    __tablename__ = "purchases"
    __table_args__ = (
        CheckConstraint("total_amount >= 0 AND total_amount <> 'NaN'::numeric", name="ck_purchases_total_nonnegative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), nullable=False)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), nullable=False)
    employee_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    purchase_date: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)

    supplier: Mapped["Supplier"] = relationship(back_populates="purchases")
    store: Mapped["Store"] = relationship(back_populates="purchases")
    employee: Mapped["User"] = relationship(back_populates="purchases")
    items: Mapped[list["PurchaseItem"]] = relationship(
        back_populates="purchase", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"Purchase(id={self.id!r}, store_id={self.store_id!r}, total_amount={self.total_amount!r})"


class PurchaseItem(Base):
    __tablename__ = "purchase_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_purchase_items_quantity_positive"),
        CheckConstraint("price > 0 AND price <> 'NaN'::numeric", name="ck_purchase_items_price_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    purchase_id: Mapped[int] = mapped_column(ForeignKey("purchases.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    purchase: Mapped["Purchase"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship(back_populates="purchase_items")

    def __repr__(self) -> str:
        return f"PurchaseItem(purchase_id={self.purchase_id!r}, product_id={self.product_id!r}, quantity={self.quantity!r})"
