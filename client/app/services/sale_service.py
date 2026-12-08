"""Sale (checkout) service.

Like purchases, a sale is one atomic transaction: stock availability is
checked, the ``Sale``/``SaleItem`` rows are inserted and every affected
``Stock`` row is decreased, all inside a single ``session_scope``. If any
item is out of stock the whole sale is rejected before anything is written.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Sequence

from app.db.session import session_scope
from app.models.sale import Sale, SaleItem
from app.repositories.product_repository import ProductRepository
from app.repositories.sale_repository import SaleRepository
from app.repositories.stock_repository import StockRepository
from app.repositories.store_repository import StoreRepository
from app.services.auth_service import CurrentUser
from app.services.exceptions import (
    InsufficientStockError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)


@dataclass(frozen=True)
class SaleItemInput:
    product_id: int
    quantity: int
    price: Decimal


class SaleService:
    def __init__(self) -> None:
        self._sales = SaleRepository()
        self._products = ProductRepository()
        self._stocks = StockRepository()
        self._stores = StoreRepository()

    def list_sales(
        self,
        actor: CurrentUser,
        *,
        store_id: int | None = None,
        employee_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> Sequence[Sale]:
        effective_store_id = store_id
        if not actor.is_admin:
            if store_id is not None and store_id != actor.store_id:
                raise PermissionDeniedError("Доступны продажи только своего магазина.")
            effective_store_id = actor.store_id

        with session_scope() as session:
            sales = self._sales.search(
                session,
                store_id=effective_store_id,
                employee_id=employee_id,
                date_from=date_from,
                date_to=date_to,
            )
            session.expunge_all()
            return sales

    def create_sale(
        self, actor: CurrentUser, store_id: int, items: Sequence[SaleItemInput]
    ) -> Sale:
        if not actor.is_admin and store_id != actor.store_id:
            raise PermissionDeniedError(
                "Можно оформлять продажу только в своём магазине."
            )
        if not items:
            raise ValidationError("Добавьте хотя бы одну позицию продажи.")
        for item in items:
            if item.quantity <= 0:
                raise ValidationError("Количество должно быть больше нуля.")
            if not item.price.is_finite() or item.price <= 0:
                raise ValidationError("Цена должна быть больше нуля.")

        with session_scope() as session:
            store = self._stores.get_by_id(session, store_id, for_share=True)
            if store is None:
                raise NotFoundError("Магазин не найден.")
            if not store.is_active:
                raise ValidationError("Магазин отключён. Продажу оформить нельзя.")

            total = Decimal("0")
            sale = Sale(
                store_id=store_id,
                employee_id=actor.id,
                sale_date=datetime.now(),
                total_amount=Decimal("0"),
            )
            session.add(sale)
            session.flush()

            for item in sorted(items, key=lambda item: item.product_id):
                product = self._products.get_by_id(session, item.product_id, for_share=True)
                if product is None:
                    raise NotFoundError("Один из товаров не найден.")
                if not product.is_active:
                    raise ValidationError(f"Товар «{product.name}» отключён.")
                if item.price != product.price:
                    raise ValidationError(
                        f"Цена товара «{product.name}» изменилась на {product.price:.2f}. "
                        "Откройте форму продажи заново, чтобы загрузить актуальную цену."
                    )

                stock = self._stocks.get_by_store_and_product(
                    session, store_id, item.product_id, for_update=True
                )
                available = stock.quantity if stock is not None else 0
                if available < item.quantity:
                    raise InsufficientStockError(product.name, available, item.quantity)

                session.add(
                    SaleItem(
                        sale_id=sale.id,
                        product_id=item.product_id,
                        quantity=item.quantity,
                        price=product.price,
                    )
                )
                total += product.price * item.quantity
                stock.quantity -= item.quantity

            sale.total_amount = total
            session.flush()
            session.expunge(sale)
            return sale
