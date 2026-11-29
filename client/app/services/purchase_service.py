"""Purchase (goods receipt) service.

Creating a purchase is one atomic business transaction: the ``Purchase`` and
its ``PurchaseItem`` rows are inserted and every affected ``Stock`` row is
increased, all inside a single ``session_scope`` so a failure at any step
rolls back the whole operation (see the module-level requirement that a
purchase must never be left half-applied).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Sequence

from app.db.session import session_scope
from app.models.purchase import Purchase, PurchaseItem
from app.models.stock import Stock
from app.repositories.product_repository import ProductRepository
from app.repositories.purchase_repository import PurchaseRepository
from app.repositories.stock_repository import StockRepository
from app.repositories.store_repository import StoreRepository
from app.repositories.supplier_repository import SupplierRepository
from app.services.auth_service import CurrentUser
from app.services.exceptions import NotFoundError, ValidationError
from app.services.permissions import ensure_admin


@dataclass(frozen=True)
class PurchaseItemInput:
    product_id: int
    quantity: int
    price: Decimal


class PurchaseService:
    def __init__(self) -> None:
        self._purchases = PurchaseRepository()
        self._products = ProductRepository()
        self._stocks = StockRepository()
        self._stores = StoreRepository()
        self._suppliers = SupplierRepository()

    def list_purchases(
        self,
        actor: CurrentUser,
        *,
        store_id: int | None = None,
        supplier_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> Sequence[Purchase]:
        ensure_admin(actor)
        with session_scope() as session:
            purchases = self._purchases.search(
                session,
                store_id=store_id,
                supplier_id=supplier_id,
                date_from=date_from,
                date_to=date_to,
            )
            session.expunge_all()
            return purchases

    def create_purchase(
        self,
        actor: CurrentUser,
        supplier_id: int,
        store_id: int,
        items: Sequence[PurchaseItemInput],
    ) -> Purchase:
        ensure_admin(actor)
        if not items:
            raise ValidationError("Добавьте хотя бы одну позицию поставки.")
        for item in items:
            if item.quantity <= 0:
                raise ValidationError("Количество должно быть больше нуля.")
            if item.price <= 0:
                raise ValidationError("Закупочная цена должна быть больше нуля.")

        with session_scope() as session:
            if self._suppliers.get_by_id(session, supplier_id) is None:
                raise NotFoundError("Поставщик не найден.")
            store = self._stores.get_by_id(session, store_id)
            if store is None:
                raise NotFoundError("Магазин не найден.")

            total = Decimal("0")
            purchase = Purchase(
                supplier_id=supplier_id,
                store_id=store_id,
                employee_id=actor.id,
                purchase_date=datetime.now(),
                total_amount=Decimal("0"),
            )
            session.add(purchase)
            session.flush()

            for item in items:
                product = self._products.get_by_id(session, item.product_id)
                if product is None:
                    raise NotFoundError("Один из товаров не найден.")

                session.add(
                    PurchaseItem(
                        purchase_id=purchase.id,
                        product_id=item.product_id,
                        quantity=item.quantity,
                        price=item.price,
                    )
                )
                total += item.price * item.quantity

                stock = self._stocks.get_by_store_and_product(
                    session, store_id, item.product_id, for_update=True
                )
                if stock is None:
                    stock = Stock(
                        store_id=store_id, product_id=item.product_id, quantity=0
                    )
                    session.add(stock)
                    session.flush()
                stock.quantity += item.quantity

            purchase.total_amount = total
            session.flush()
            session.expunge(purchase)
            return purchase
