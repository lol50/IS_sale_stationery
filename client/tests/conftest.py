from __future__ import annotations

import os
from dataclasses import replace
from decimal import Decimal

import pytest
from sqlalchemy import text

from app.core.config import get_database_settings
from app.core.security import hash_password
from app.db.session import configure_engine, session_scope
from app.models.category import Category
from app.models.enums import UserRole
from app.models.product import Product
from app.models.store import Store
from app.models.supplier import Supplier
from app.models.user import User
from app.services.auth_service import CurrentUser

_TABLES = (
    "audit_log",
    "users",
    "stocks",
    "purchase_items",
    "sale_items",
    "purchases",
    "sales",
    "products",
    "suppliers",
    "categories",
    "stores",
)


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "no_db: test does not touch the database")


@pytest.fixture(scope="session")
def test_engine():
    settings = get_database_settings()
    test_name = os.getenv("STATIONERY_TEST_DATABASE", "")
    if not test_name.endswith("_test") or test_name == settings.name:
        pytest.fail(
            "Задайте STATIONERY_TEST_DATABASE с именем отдельной базы, оканчивающимся на _test.",
            pytrace=False,
        )
    engine = configure_engine(replace(settings, name=test_name))
    yield engine
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_database(request: pytest.FixtureRequest):
    if request.node.get_closest_marker("no_db") is not None:
        yield
        return
    engine = request.getfixturevalue("test_engine")
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {', '.join(_TABLES)} RESTART IDENTITY CASCADE"))
    yield


@pytest.fixture
def store() -> Store:
    with session_scope() as session:
        s = Store(name="Магазин №1", address="ул. Тестовая, 1", is_active=True)
        session.add(s)
        session.flush()
        session.expunge(s)
        return s


@pytest.fixture
def category() -> Category:
    with session_scope() as session:
        c = Category(name="Тетради")
        session.add(c)
        session.flush()
        session.expunge(c)
        return c


@pytest.fixture
def product(category: Category) -> Product:
    with session_scope() as session:
        p = Product(
            name="Тетрадь 12 листов",
            sku="NB-012",
            category_id=category.id,
            price=Decimal("18.00"),
            unit="шт",
            is_active=True,
        )
        session.add(p)
        session.flush()
        session.expunge(p)
        return p


@pytest.fixture
def supplier() -> Supplier:
    with session_scope() as session:
        s = Supplier(
            name="ООО «КанцОпт»",
            contact_person="Иванова Анна",
            phone="+7 900 000-00-00",
            email="a@example.com",
            address="г. Москва, ул. Складская, 3",
        )
        session.add(s)
        session.flush()
        session.expunge(s)
        return s


@pytest.fixture
def admin_actor() -> CurrentUser:
    with session_scope() as session:
        user = User(
            full_name="Админ Тестовый",
            login="test_admin",
            password_hash=hash_password("admin123"),
            role=UserRole.ADMIN,
            store_id=None,
            is_active=True,
        )
        session.add(user)
        session.flush()
        return CurrentUser(
            id=user.id, full_name=user.full_name, login=user.login, role=user.role, store_id=None
        )


@pytest.fixture
def employee_actor(store: Store) -> CurrentUser:
    with session_scope() as session:
        user = User(
            full_name="Сотрудник Тестовый",
            login="test_employee",
            password_hash=hash_password("emp12345"),
            role=UserRole.EMPLOYEE,
            store_id=store.id,
            is_active=True,
        )
        session.add(user)
        session.flush()
        return CurrentUser(
            id=user.id, full_name=user.full_name, login=user.login, role=user.role, store_id=store.id
        )
