from __future__ import annotations

from typing import Sequence

from app.db.session import session_scope
from app.models.category import Category
from app.repositories.category_repository import CategoryRepository
from app.repositories.product_repository import ProductRepository
from app.services.auth_service import CurrentUser
from app.services.exceptions import DuplicateError, NotFoundError, ValidationError
from app.services.permissions import ensure_admin


class CategoryService:
    def __init__(self) -> None:
        self._categories = CategoryRepository()
        self._products = ProductRepository()

    def list_categories(self) -> Sequence[Category]:
        with session_scope() as session:
            categories = self._categories.list_all(session)
            session.expunge_all()
            return categories

    def create(self, actor: CurrentUser, name: str) -> Category:
        ensure_admin(actor)
        name = name.strip()
        if not name:
            raise ValidationError("Название категории не может быть пустым.")
        with session_scope() as session:
            if self._categories.get_by_name(session, name) is not None:
                raise DuplicateError(f"Категория «{name}» уже существует.")
            category = self._categories.add(session, Category(name=name))
            session.expunge(category)
            return category

    def update(self, actor: CurrentUser, category_id: int, name: str) -> Category:
        ensure_admin(actor)
        name = name.strip()
        if not name:
            raise ValidationError("Название категории не может быть пустым.")
        with session_scope() as session:
            category = self._categories.get_by_id(session, category_id)
            if category is None:
                raise NotFoundError("Категория не найдена.")
            existing = self._categories.get_by_name(session, name)
            if existing is not None and existing.id != category_id:
                raise DuplicateError(f"Категория «{name}» уже существует.")
            category.name = name
            session.flush()
            session.expunge(category)
            return category

    def delete(self, actor: CurrentUser, category_id: int) -> None:
        ensure_admin(actor)
        with session_scope() as session:
            category = self._categories.get_by_id(session, category_id)
            if category is None:
                raise NotFoundError("Категория не найдена.")
            products = self._products.search(session, category_id=category_id)
            if products:
                raise ValidationError(
                    "Нельзя удалить категорию, к которой привязаны товары. "
                    "Сначала перенесите или деактивируйте товары этой категории."
                )
            self._categories.delete(session, category)
