from __future__ import annotations

from decimal import Decimal

import pytest

from app.db.session import session_scope
from app.models.product import Product
from app.models.stock import Stock
from app.models.store import Store
from app.repositories.stock_repository import StockRepository
from app.services.auth_service import CurrentUser
from app.services.exceptions import InsufficientStockError, PermissionDeniedError, ValidationError
from app.services.sale_service import SaleItemInput, SaleService


def _set_stock(store_id: int, product_id: int, quantity: int) -> None:
    with session_scope() as session:
        session.add(Stock(store_id=store_id, product_id=product_id, quantity=quantity))


def _stock_quantity(store_id: int, product_id: int) -> int:
    with session_scope() as session:
        stock = StockRepository().get_by_store_and_product(session, store_id, product_id)
        return stock.quantity if stock else 0


def test_create_sale_decreases_stock(employee_actor: CurrentUser, store: Store, product: Product):
    _set_stock(store.id, product.id, 20)
    service = SaleService()
    sale = service.create_sale(
        employee_actor, store.id, [SaleItemInput(product_id=product.id, quantity=5, price=Decimal("18.00"))]
    )
    assert sale.total_amount == Decimal("90.00")
    assert _stock_quantity(store.id, product.id) == 15


def test_sale_rejects_insufficient_stock(
    employee_actor: CurrentUser, store: Store, product: Product
):
    _set_stock(store.id, product.id, 3)
    service = SaleService()
    with pytest.raises(InsufficientStockError):
        service.create_sale(
            employee_actor,
            store.id,
            [SaleItemInput(product_id=product.id, quantity=10, price=Decimal("18.00"))],
        )
    # Stock must be untouched after a rejected sale.
    assert _stock_quantity(store.id, product.id) == 3


def test_sale_is_atomic_when_second_item_is_out_of_stock(
    employee_actor: CurrentUser, store: Store, product: Product
):
    _set_stock(store.id, product.id, 5)
    service = SaleService()
    items = [
        SaleItemInput(product_id=product.id, quantity=3, price=Decimal("18.00")),
        SaleItemInput(product_id=product.id, quantity=10, price=Decimal("18.00")),
    ]
    with pytest.raises(InsufficientStockError):
        service.create_sale(employee_actor, store.id, items)

    # The first item's deduction must be rolled back together with the whole transaction.
    assert _stock_quantity(store.id, product.id) == 5


def test_sale_rejects_empty_items(employee_actor: CurrentUser, store: Store):
    service = SaleService()
    with pytest.raises(ValidationError):
        service.create_sale(employee_actor, store.id, [])


def test_employee_cannot_sell_in_another_store(
    employee_actor: CurrentUser, product: Product
):
    with session_scope() as session:
        from app.models.store import Store as StoreModel

        other_store = StoreModel(name="Другой магазин", address="ул. Иная, 5", is_active=True)
        session.add(other_store)
        session.flush()
        other_store_id = other_store.id
    _set_stock(other_store_id, product.id, 20)

    service = SaleService()
    with pytest.raises(PermissionDeniedError):
        service.create_sale(
            employee_actor,
            other_store_id,
            [SaleItemInput(product_id=product.id, quantity=1, price=Decimal("18.00"))],
        )
