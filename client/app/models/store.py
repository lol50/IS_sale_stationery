from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.purchase import Purchase
    from app.models.sale import Sale
    from app.models.stock import Stock
    from app.models.user import User


class Store(Base):
    __tablename__ = "stores"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    employees: Mapped[list["User"]] = relationship(back_populates="store")
    stocks: Mapped[list["Stock"]] = relationship(back_populates="store")
    purchases: Mapped[list["Purchase"]] = relationship(back_populates="store")
    sales: Mapped[list["Sale"]] = relationship(back_populates="store")

    def __repr__(self) -> str:
        return f"Store(id={self.id!r}, name={self.name!r})"
