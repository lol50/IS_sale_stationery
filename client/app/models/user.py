from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Boolean, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import UserRole

if TYPE_CHECKING:
    from app.models.purchase import Purchase
    from app.models.sale import Sale
    from app.models.store import Store


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role <> 'EMPLOYEE' OR store_id IS NOT NULL", name="ck_users_employee_store"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    login: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole, name="user_role"), nullable=False)
    store_id: Mapped[Optional[int]] = mapped_column(ForeignKey("stores.id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    store: Mapped[Optional["Store"]] = relationship(back_populates="employees")
    sales: Mapped[list["Sale"]] = relationship(back_populates="employee")
    purchases: Mapped[list["Purchase"]] = relationship(back_populates="employee")

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, login={self.login!r}, role={self.role!r})"
