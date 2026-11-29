from __future__ import annotations

from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self) -> None:
        super().__init__(User)

    def get_by_login(self, session: Session, login: str) -> User | None:
        return session.scalars(select(User).where(User.login == login)).first()

    def list_all(self, session: Session) -> Sequence[User]:
        return session.scalars(
            select(User).options(joinedload(User.store)).order_by(User.full_name)
        ).all()
