from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy import select

from app.db.session import session_scope
from app.models.audit_log import AuditLog
from app.models.category import Category
from app.services.auth_service import CurrentUser
from app.services.exceptions import DuplicateError, PermissionDeniedError, ValidationError
from app.services.product_service import ProductService


def test_create_product(admin_actor: CurrentUser, category: Category):
    service = ProductService()
    product = service.create(admin_actor, "Ручка синяя", "PN-001", category.id, Decimal("25.00"), "шт")
    assert product.id is not None
    assert product.sku == "PN-001"
    assert product.is_active is True

    with session_scope() as session:
        entry = session.scalars(select(AuditLog)).one()
        assert entry.user_login == admin_actor.login
        assert entry.action == "PRODUCT_CREATED"
        assert product.name in entry.details


def test_create_duplicate_sku_rejected(admin_actor: CurrentUser, category: Category):
    service = ProductService()
    service.create(admin_actor, "Ручка синяя", "PN-001", category.id, Decimal("25.00"), "шт")
    with pytest.raises(DuplicateError):
        service.create(admin_actor, "Ручка чёрная", "PN-001", category.id, Decimal("30.00"), "шт")


def test_create_product_rejects_non_positive_price(admin_actor: CurrentUser, category: Category):
    service = ProductService()
    with pytest.raises(ValidationError):
        service.create(admin_actor, "Ручка синяя", "PN-002", category.id, Decimal("0.00"), "шт")


def test_update_product(admin_actor: CurrentUser, category: Category):
    service = ProductService()
    product = service.create(admin_actor, "Ручка синяя", "PN-001", category.id, Decimal("25.00"), "шт")
    updated = service.update(
        admin_actor, product.id, "Ручка синяя (новая)", "PN-001", category.id, Decimal("30.00"), "шт"
    )
    assert updated.name == "Ручка синяя (новая)"
    assert updated.price == Decimal("30.00")


def test_delete_deactivates_instead_of_removing(admin_actor: CurrentUser, category: Category):
    service = ProductService()
    product = service.create(admin_actor, "Ручка синяя", "PN-001", category.id, Decimal("25.00"), "шт")
    service.delete(admin_actor, product.id)
    products = service.list_products()
    still_present = next(p for p in products if p.id == product.id)
    assert still_present.is_active is False


def test_employee_cannot_create_product(employee_actor: CurrentUser, category: Category):
    service = ProductService()
    with pytest.raises(PermissionDeniedError):
        service.create(employee_actor, "Ручка синяя", "PN-001", category.id, Decimal("25.00"), "шт")


def test_search_by_text(admin_actor: CurrentUser, category: Category):
    service = ProductService()
    service.create(admin_actor, "Тетрадь общая", "NB-100", category.id, Decimal("50.00"), "шт")
    service.create(admin_actor, "Ручка синяя", "PN-001", category.id, Decimal("25.00"), "шт")
    results = service.search(text="тетрадь")
    assert len(results) == 1
    assert results[0].sku == "NB-100"
