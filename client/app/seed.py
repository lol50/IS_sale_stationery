"""Populates a freshly migrated database with minimal demo/test data.

Run with:  python -m app.seed
Safe to re-run: it exits early if the admin user already exists.
"""

from __future__ import annotations

import sys
from decimal import Decimal

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app.core.security import hash_password
from app.db.session import session_scope
from app.models.category import Category
from app.models.enums import UserRole
from app.models.product import Product
from app.models.stock import Stock
from app.models.store import Store
from app.models.supplier import Supplier
from app.models.user import User


def seed() -> None:
    with session_scope() as session:
        existing_admin = session.query(User).filter_by(login="admin").first()
        if existing_admin is not None:
            print("Тестовые данные уже созданы, повторный запуск не требуется.")
            return

        store1 = Store(name="Магазин №1 (ул. Ленина, 10)", address="ул. Ленина, 10", is_active=True)
        store2 = Store(name="Магазин №2 (пр. Мира, 25)", address="пр. Мира, 25", is_active=True)
        session.add_all([store1, store2])
        session.flush()

        categories = {
            name: Category(name=name)
            for name in [
                "Канцелярские принадлежности",
                "Тетради",
                "Ручки",
                "Карандаши",
                "Бумага",
                "Папки",
            ]
        }
        session.add_all(categories.values())
        session.flush()

        supplier1 = Supplier(
            name="ООО «КанцОпт»",
            contact_person="Иванова Анна",
            phone="+7 (495) 100-10-10",
            email="sales@kanzopt.example",
            address="г. Москва, ул. Складская, 3",
        )
        supplier2 = Supplier(
            name="ИП Смирнов Д.А.",
            contact_person="Смирнов Дмитрий",
            phone="+7 (812) 200-20-20",
            email="d.smirnov@supplier.example",
            address="г. Санкт-Петербург, пр. Оптовый, 7",
        )
        session.add_all([supplier1, supplier2])
        session.flush()

        products = [
            Product(
                name="Тетрадь 12 листов, клетка",
                sku="NB-012",
                category=categories["Тетради"],
                price=Decimal("18.00"),
                unit="шт",
            ),
            Product(
                name="Тетрадь 48 листов, линия",
                sku="NB-048",
                category=categories["Тетради"],
                price=Decimal("55.00"),
                unit="шт",
            ),
            Product(
                name="Ручка шариковая синяя",
                sku="PN-BL-01",
                category=categories["Ручки"],
                price=Decimal("25.00"),
                unit="шт",
            ),
            Product(
                name="Ручка гелевая чёрная",
                sku="PN-BK-02",
                category=categories["Ручки"],
                price=Decimal("45.00"),
                unit="шт",
            ),
            Product(
                name="Карандаш чернографитный HB",
                sku="PC-HB-01",
                category=categories["Карандаши"],
                price=Decimal("15.00"),
                unit="шт",
            ),
            Product(
                name="Бумага офисная А4, 500 листов",
                sku="PP-A4-500",
                category=categories["Бумага"],
                price=Decimal("320.00"),
                unit="уп",
            ),
            Product(
                name="Папка-скоросшиватель А4",
                sku="FL-A4-01",
                category=categories["Папки"],
                price=Decimal("30.00"),
                unit="шт",
            ),
            Product(
                name="Ластик канцелярский",
                sku="ER-001",
                category=categories["Канцелярские принадлежности"],
                price=Decimal("12.00"),
                unit="шт",
            ),
        ]
        session.add_all(products)
        session.flush()

        admin = User(
            full_name="Администратор системы",
            login="admin",
            password_hash=hash_password("admin"),
            role=UserRole.ADMIN,
            store_id=None,
            is_active=True,
        )
        employee1 = User(
            full_name="Петрова Мария Ивановна",
            login="petrova",
            password_hash=hash_password("petrova123"),
            role=UserRole.EMPLOYEE,
            store_id=store1.id,
            is_active=True,
        )
        employee2 = User(
            full_name="Сидоров Игорь Николаевич",
            login="sidorov",
            password_hash=hash_password("sidorov123"),
            role=UserRole.EMPLOYEE,
            store_id=store2.id,
            is_active=True,
        )
        session.add_all([admin, employee1, employee2])
        session.flush()

        initial_quantities_store1 = [40, 25, 60, 30, 50, 15, 35, 70]
        initial_quantities_store2 = [20, 10, 45, 20, 30, 8, 18, 40]
        for product, qty in zip(products, initial_quantities_store1):
            session.add(Stock(store_id=store1.id, product_id=product.id, quantity=qty))
        for product, qty in zip(products, initial_quantities_store2):
            session.add(Stock(store_id=store2.id, product_id=product.id, quantity=qty))

        print("Тестовые данные успешно созданы.")
        print("Учебные тестовые учётные данные:")
        print("  ADMIN:    login=admin    password=admin")
        print("  EMPLOYEE: login=petrova  password=petrova123  (Магазин №1)")
        print("  EMPLOYEE: login=sidorov  password=sidorov123  (Магазин №2)")


if __name__ == "__main__":
    seed()
