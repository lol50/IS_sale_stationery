from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QHBoxLayout,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.services.auth_service import CurrentUser
from app.services.exceptions import AppError, describe_error
from app.services.product_service import ProductService
from app.services.sale_service import SaleItemInput, SaleService
from app.services.store_service import StoreService
from app.services.user_service import UserService
from app.ui.dialogs.sale_dialog import SaleDialog
from app.ui.widgets.searchable_combo import make_searchable, replace_options, selected_option_index


class SalesWidget(QWidget):
    def __init__(self, actor: CurrentUser, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._actor = actor
        self._service = SaleService()
        self._store_service = StoreService()
        self._product_service = ProductService()
        self._user_service = UserService()

        self._store_filter = QComboBox()
        self._employee_filter = QComboBox()
        if actor.is_admin:
            make_searchable(self._store_filter, placeholder="Все магазины (поиск)...")
            make_searchable(self._employee_filter, placeholder="Все сотрудники (поиск)...")
            for combo in (self._store_filter, self._employee_filter):
                combo.activated.connect(self._refresh_rows)
                combo.editTextChanged.connect(self._on_filter_text_changed)
        else:
            self._store_filter.setEnabled(False)
            self._employee_filter.hide()

        self._date_filter_check = QCheckBox("Фильтр по дате")
        self._date_filter_check.toggled.connect(self._refresh_rows)
        self._date_from = QDateEdit(date.today() - timedelta(days=30))
        self._date_from.setCalendarPopup(True)
        self._date_to = QDateEdit(date.today())
        self._date_to.setCalendarPopup(True)
        self._date_from.dateChanged.connect(self._refresh_rows)
        self._date_to.dateChanged.connect(self._refresh_rows)

        new_sale_button = QPushButton("Новая продажа")
        new_sale_button.clicked.connect(self._on_new_sale)
        new_sale_button.setStyleSheet("""
            QPushButton {
                background-color: #BAF3C6;
                border: none;
                border-radius: 4px;
                padding: 6px 16px;
                color: #000000;
            }
            QPushButton:hover {
                background-color: #A5E8B3;
            }
            QPushButton:pressed {
                background-color: #90DC9F;
            }
        """)

        refresh_button = QPushButton("Обновить")
        refresh_button.clicked.connect(self.refresh)

        self._table = QTableWidget(0, 5)
        self._table.setHorizontalHeaderLabels(["ID", "Дата", "Магазин", "Сотрудник", "Сумма"])
        self._table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)

        filter_bar = QHBoxLayout()
        filter_bar.addWidget(self._store_filter)
        filter_bar.addWidget(self._employee_filter)
        filter_bar.addWidget(self._date_filter_check)
        filter_bar.addWidget(self._date_from)
        filter_bar.addWidget(self._date_to)

        toolbar = QHBoxLayout()
        toolbar.addWidget(new_sale_button)
        toolbar.addWidget(refresh_button)
        toolbar.addStretch()

        layout = QVBoxLayout()
        layout.addLayout(filter_bar)
        layout.addLayout(toolbar)
        layout.addWidget(self._table)
        self.setLayout(layout)

    def _on_filter_text_changed(self, text: str) -> None:
        if not text.strip():
            self._refresh_rows()

    def _selected_store_id(self) -> int | None:
        if not self._actor.is_admin:
            return self._actor.store_id
        return self._store_filter.itemData(selected_option_index(self._store_filter))

    def _selected_employee_id(self) -> int | None:
        if not self._actor.is_admin:
            return None
        return self._employee_filter.itemData(selected_option_index(self._employee_filter))

    def _reload_filters(self) -> None:
        stores = self._store_service.list_stores()
        if self._actor.is_admin:
            users = self._user_service.list_users()
            replace_options(
                self._store_filter,
                [("Все магазины", None)] + [(f"{s.name} ({s.address})", s.id) for s in stores],
            )
            replace_options(
                self._employee_filter,
                [("Все сотрудники", None)] + [(user.full_name, user.id) for user in users],
            )
        else:
            store_id = self._actor.store_id
            name = next((store.name for store in stores if store.id == store_id), "—")
            replace_options(self._store_filter, [(name, store_id)])

    def refresh(self) -> None:
        try:
            self._reload_filters()
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Продажи", describe_error(exc))
            return
        self._refresh_rows()

    def _refresh_rows(self) -> None:
        date_from = self._date_from.date().toPython() if self._date_filter_check.isChecked() else None
        date_to = self._date_to.date().toPython() if self._date_filter_check.isChecked() else None
        try:
            sales = self._service.list_sales(
                self._actor,
                store_id=self._selected_store_id(),
                employee_id=self._selected_employee_id(),
                date_from=date_from,
                date_to=date_to,
            )
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Продажи", describe_error(exc))
            return
        self._table.setRowCount(len(sales))
        for row, sale in enumerate(sales):
            self._table.setItem(row, 0, QTableWidgetItem(str(sale.id)))
            self._table.setItem(row, 1, QTableWidgetItem(sale.sale_date.strftime("%d.%m.%Y %H:%M")))
            self._table.setItem(row, 2, QTableWidgetItem(sale.store.name))
            self._table.setItem(row, 3, QTableWidgetItem(sale.employee.full_name))
            self._table.setItem(row, 4, QTableWidgetItem(f"{sale.total_amount:.2f}"))

    def _on_new_sale(self) -> None:
        try:
            stores = self._store_service.list_stores(only_active=True)
            if not self._actor.is_admin:
                stores = [store for store in stores if store.id == self._actor.store_id]
            products = self._product_service.search(only_active=True)
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Продажа", describe_error(exc))
            return
        if not stores or not products:
            QMessageBox.information(
                self,
                "Новая продажа",
                "Для оформления продажи нужны хотя бы один активный магазин и один активный товар.",
            )
            return
        dialog = SaleDialog(self._actor, stores, products, self)
        if dialog.exec():
            try:
                items = [
                    SaleItemInput(product_id=i.product_id, quantity=i.quantity, price=i.price)
                    for i in dialog.items
                ]
                self._service.create_sale(self._actor, dialog.store_id, items)
                self.refresh()
            except (AppError, SQLAlchemyError) as exc:
                QMessageBox.warning(self, "Продажа", describe_error(exc))