"""Generic CRUD repository shared by all entity-specific repositories.

Repositories are stateless: every method receives the ``Session`` to use,
so that transaction boundaries (commit/rollback) stay owned by the service
layer via ``session_scope``.
"""

from __future__ import annotations

from typing import Generic, Sequence, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    model: type[ModelT]

    def __init__(self, model: type[ModelT]) -> None:
        self.model = model

    def get_by_id(
        self, session: Session, entity_id: int, *, for_share: bool = False
    ) -> ModelT | None:
        return session.get(self.model, entity_id, with_for_update={"read": True} if for_share else None)

    def list_all(self, session: Session) -> Sequence[ModelT]:
        return session.scalars(select(self.model)).all()

    def add(self, session: Session, entity: ModelT) -> ModelT:
        session.add(entity)
        session.flush()
        return entity

    def delete(self, session: Session, entity: ModelT) -> None:
        session.delete(entity)
        session.flush()
