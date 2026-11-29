from __future__ import annotations

import pytest

from app.models.store import Store
from app.services.auth_service import CurrentUser
from app.services.category_service import CategoryService
from app.services.exceptions import PermissionDeniedError
from app.services.stock_service import StockService
from app.services.store_service import StoreService


def test_employee_cannot_create_category(employee_actor: CurrentUser):
    with pytest.raises(PermissionDeniedError):
        CategoryService().create(employee_actor, "Новая категория")


def test_employee_cannot_create_store(employee_actor: CurrentUser):
    with pytest.raises(PermissionDeniedError):
        StoreService().create(employee_actor, "Новый магазин", "Адрес")


def test_admin_can_create_category(admin_actor: CurrentUser):
    category = CategoryService().create(admin_actor, "Новая категория")
    assert category.id is not None


def test_employee_cannot_view_another_stores_stock(employee_actor: CurrentUser, store: Store):
    other_store_id = store.id + 999  # any id different from the employee's own store
    with pytest.raises(PermissionDeniedError):
        StockService().list_stocks(employee_actor, store_id=other_store_id)


def test_employee_can_view_own_stores_stock(employee_actor: CurrentUser, store: Store):
    stocks = StockService().list_stocks(employee_actor, store_id=store.id)
    assert stocks == []  # no stock rows yet, but the call must not raise


def test_admin_can_view_any_store_stock(admin_actor: CurrentUser, store: Store):
    stocks = StockService().list_stocks(admin_actor, store_id=store.id)
    assert stocks == []
