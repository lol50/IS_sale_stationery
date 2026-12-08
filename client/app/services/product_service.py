from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Sequence

from app.db.session import session_scope
from app.models.product import Product
from app.repositories.category_repository import CategoryRepository
from app.repositories.product_repository import ProductRepository
from app.services.audit_service import log_action
from app.services.auth_service import CurrentUser
from app.services.exceptions import DuplicateError, NotFoundError, ValidationError
from app.services.permissions import ensure_admin


def _validate_common(name: str, sku: str, price: Decimal, unit: str) -> None:
    if not name.strip():
        raise ValidationError("Название товара не может быть пустым.")
    if not sku.strip():
        raise ValidationError("Артикул не может быть пустым.")
    if not unit.strip():
        raise ValidationError("Укажите единицу измерения.")
    if not price.is_finite() or price <= 0:
        raise ValidationError("Цена должна быть больше нуля.")


class ProductService:
    def __init__(self) -> None:
        self._products = ProductRepository()
        self._categories = CategoryRepository()

    def list_products(self) -> Sequence[Product]:
        with session_scope() as session:
            products = self._products.list_all(session)
            session.expunge_all()
            return products

    def search(
        self, *, text: str | None = None, category_id: int | None = None, only_active: bool = False
    ) -> Sequence[Product]:
        with session_scope() as session:
            products = self._products.search(
                session, text=text, category_id=category_id, only_active=only_active
            )
            session.expunge_all()
            return products

    def create(
        self,
        actor: CurrentUser,
        name: str,
        sku: str,
        category_id: int,
        price: Decimal,
        unit: str,
    ) -> Product:
        ensure_admin(actor)
        _validate_common(name, sku, price, unit)
        with session_scope() as session:
            if self._categories.get_by_id(session, category_id) is None:
                raise NotFoundError("Выбранная категория не найдена.")
            if self._products.get_by_sku(session, sku.strip()) is not None:
                raise DuplicateError(f"Товар с артикулом «{sku}» уже существует.")
            product = self._products.add(
                session,
                Product(
                    name=name.strip(),
                    sku=sku.strip(),
                    category_id=category_id,
                    price=price,
                    unit=unit.strip(),
                    is_active=True,
                ),
            )
            log_action(
                session,
                actor.login,
                "PRODUCT_CREATED",
                f"Добавлен товар: {product.name}"
            )
            session.expunge(product)
            return product

    def update(
        self,
        actor: CurrentUser,
        product_id: int,
        name: str,
        sku: str,
        category_id: int,
        price: Decimal,
        unit: str,
    ) -> Product:
        ensure_admin(actor)
        _validate_common(name, sku, price, unit)
        with session_scope() as session:
            product = self._products.get_by_id(session, product_id)
            if product is None:
                raise NotFoundError("Товар не найден.")
            if self._categories.get_by_id(session, category_id) is None:
                raise NotFoundError("Выбранная категория не найдена.")
            existing = self._products.get_by_sku(session, sku.strip())
            if existing is not None and existing.id != product_id:
                raise DuplicateError(f"Товар с артикулом «{sku}» уже существует.")
            product.name = name.strip()
            product.sku = sku.strip()
            product.category_id = category_id
            product.price = price
            product.unit = unit.strip()
            session.flush()
            session.expunge(product)
            return product

    def set_active(self, actor: CurrentUser, product_id: int, is_active: bool) -> None:
        ensure_admin(actor)
        with session_scope() as session:
            product = self._products.get_by_id(session, product_id)
            if product is None:
                raise NotFoundError("Товар не найден.")
            product.is_active = is_active

    def delete(self, actor: CurrentUser, product_id: int) -> None:
        """Deactivates the product; purchase/sale history must stay intact."""
        self.set_active(actor, product_id, False)


def parse_price(raw: str) -> Decimal:
    try:
        value = Decimal(raw.replace(",", "."))
    except (InvalidOperation, AttributeError) as exc:
        raise ValidationError("Некорректный формат цены.") from exc
    if not value.is_finite() or value <= 0:
        raise ValidationError("Цена должна быть больше нуля.")
    return value
