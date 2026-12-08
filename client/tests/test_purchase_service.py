from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier

import pytest

from app.db.session import session_scope
from app.models.product import Product
from app.models.store import Store
from app.models.supplier import Supplier
from app.repositories.stock_repository import StockRepository
from app.services.auth_service import CurrentUser
from app.services.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.services.purchase_service import PurchaseItemInput, PurchaseService


def _stock_quantity(store_id: int, product_id: int) -> int:
    with session_scope() as session:
        stock = StockRepository().get_by_store_and_product(session, store_id, product_id)
        return stock.quantity if stock else 0


def test_create_purchase_increases_stock(
    admin_actor: CurrentUser, store: Store, supplier: Supplier, product: Product
):
    service = PurchaseService()
    purchase = service.create_purchase(
        admin_actor,
        supplier.id,
        store.id,
        [PurchaseItemInput(product_id=product.id, quantity=10, price=Decimal("15.00"))],
    )
    assert purchase.total_amount == Decimal("150.00")
    assert _stock_quantity(store.id, product.id) == 10

    # A second purchase must add on top of the existing stock, not replace it.
    service.create_purchase(
        admin_actor,
        supplier.id,
        store.id,
        [PurchaseItemInput(product_id=product.id, quantity=5, price=Decimal("15.00"))],
    )
    assert _stock_quantity(store.id, product.id) == 15


def test_create_purchase_rejects_empty_items(
    admin_actor: CurrentUser, store: Store, supplier: Supplier
):
    service = PurchaseService()
    with pytest.raises(ValidationError):
        service.create_purchase(admin_actor, supplier.id, store.id, [])


def test_create_purchase_is_atomic_on_invalid_product(
    admin_actor: CurrentUser, store: Store, supplier: Supplier, product: Product
):
    service = PurchaseService()
    items = [
        PurchaseItemInput(product_id=product.id, quantity=10, price=Decimal("15.00")),
        PurchaseItemInput(product_id=999999, quantity=1, price=Decimal("1.00")),
    ]
    with pytest.raises(NotFoundError):
        service.create_purchase(admin_actor, supplier.id, store.id, items)

    # Nothing should have been committed: stock for the valid item stays at zero.
    assert _stock_quantity(store.id, product.id) == 0


def test_employee_cannot_create_purchase(
    employee_actor: CurrentUser, store: Store, supplier: Supplier, product: Product
):
    service = PurchaseService()
    with pytest.raises(PermissionDeniedError):
        service.create_purchase(
            employee_actor,
            supplier.id,
            store.id,
            [PurchaseItemInput(product_id=product.id, quantity=1, price=Decimal("1.00"))],
        )


def test_concurrent_purchases_create_one_stock_row(
    admin_actor: CurrentUser, store: Store, supplier: Supplier, product: Product, monkeypatch
):
    start = Barrier(2)
    increase = StockRepository.increase

    def synchronized_increase(repo, session, store_id, product_id, quantity):
        start.wait(timeout=10)
        increase(repo, session, store_id, product_id, quantity)

    monkeypatch.setattr(StockRepository, "increase", synchronized_increase)

    def purchase(quantity: int):
        return PurchaseService().create_purchase(
            admin_actor, supplier.id, store.id, [PurchaseItemInput(product.id, quantity, Decimal("12.00"))]
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        purchases = list(executor.map(purchase, [3, 7]))

    assert purchases[0].id != purchases[1].id
    assert _stock_quantity(store.id, product.id) == 10
