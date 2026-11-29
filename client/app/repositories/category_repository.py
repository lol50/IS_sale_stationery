from __future__ import annotations

from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.repositories.base import BaseRepository


class CategoryRepository(BaseRepository[Category]):
    def __init__(self) -> None:
        super().__init__(Category)

    def list_all(self, session: Session) -> Sequence[Category]:
        return session.scalars(select(Category).order_by(Category.name)).all()

    def get_by_name(self, session: Session, name: str) -> Category | None:
        return session.scalars(select(Category).where(Category.name == name)).first()
