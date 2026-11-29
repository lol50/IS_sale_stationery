from __future__ import annotations

from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.store import Store
from app.repositories.base import BaseRepository


class StoreRepository(BaseRepository[Store]):
    def __init__(self) -> None:
        super().__init__(Store)

    def list_all(self, session: Session) -> Sequence[Store]:
        return session.scalars(select(Store).order_by(Store.name)).all()
