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
from app.services.purchase_service import PurchaseItemInput, PurchaseService
from app.services.store_service import StoreService
from app.services.supplier_service import SupplierService
from app.ui.dialogs.purchase_dialog import PurchaseDialog
from app.ui.widgets.searchable_combo import make_searchable


class PurchasesWidget(QWidget):
    def __init__(self, actor: CurrentUser, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._actor = actor
        self._service = PurchaseService()
        self._store_service = StoreService()
        self._supplier_service = SupplierService()
        self._product_service = ProductService()

        self._store_filter = QComboBox()
        self._store_filter.addItem("Все магазины", userData=None)
        for store in self._store_service.list_stores():
            label = f"{store.name} ({store.address})" if getattr(store, "address", None) else store.name
            self._store_filter.addItem(label, userData=store.id)
        make_searchable(self._store_filter, placeholder="Все магазины (поиск)...")
        self._store_filter.activated.connect(self.refresh)
        if self._store_filter.lineEdit():
            self._store_filter.lineEdit().textChanged.connect(self._on_filter_text_changed)

        self._supplier_filter = QComboBox()
        self._supplier_filter.addItem("Все поставщики", userData=None)
        for supplier in self._supplier_service.list_suppliers():
            self._supplier_filter.addItem(supplier.name, userData=supplier.id)
        make_searchable(self._supplier_filter, placeholder="Все поставщики (поиск)...")
        self._supplier_filter.activated.connect(self.refresh)
        if self._supplier_filter.lineEdit():
            self._supplier_filter.lineEdit().textChanged.connect(self._on_filter_text_changed)

        self._date_filter_check = QCheckBox("Фильтр по дате")
        self._date_filter_check.toggled.connect(self.refresh)
        self._date_from = QDateEdit(date.today() - timedelta(days=30))
        self._date_from.setCalendarPopup(True)
        self._date_to = QDateEdit(date.today())
        self._date_to.setCalendarPopup(True)
        self._date_from.dateChanged.connect(self.refresh)
        self._date_to.dateChanged.connect(self.refresh)

        new_purchase_button = QPushButton("Новая поставка")
        new_purchase_button.clicked.connect(self._on_new_purchase)
        new_purchase_button.setStyleSheet("""
            QPushButton {
                background-color: #BAF3C6;
                border: none;
                border-radius: 4px;
                padding: 6px 16px;
                color: #000000;
            }
            QPushButton:hover { background-color: #A5E8B3; }
            QPushButton:pressed { background-color: #90DC9F; }
        """)

        refresh_button = QPushButton("Обновить")
        refresh_button.clicked.connect(self.refresh)

        self._table = QTableWidget(0, 5)
        self._table.setHorizontalHeaderLabels(
            ["ID", "Дата", "Магазин", "Поставщик", "Сумма"]
        )
        self._table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)

        filter_bar = QHBoxLayout()
        filter_bar.addWidget(self._store_filter)
        filter_bar.addWidget(self._supplier_filter)
        filter_bar.addWidget(self._date_filter_check)
        filter_bar.addWidget(self._date_from)
        filter_bar.addWidget(self._date_to)

        toolbar = QHBoxLayout()
        toolbar.addWidget(new_purchase_button)
        toolbar.addWidget(refresh_button)
        toolbar.addStretch()

        layout = QVBoxLayout()
        layout.addLayout(filter_bar)
        layout.addLayout(toolbar)
        layout.addWidget(self._table)
        self.setLayout(layout)

        self.refresh()

    def _on_filter_text_changed(self, text: str) -> None:
        if not text.strip():
            self.refresh()

    def _selected_store_id(self) -> int | None:
        text = self._store_filter.currentText().strip()
        if not text:
            return None
        idx = self._store_filter.findText(text)
        return self._store_filter.itemData(idx) if idx >= 0 else None

    def _selected_supplier_id(self) -> int | None:
        text = self._supplier_filter.currentText().strip()
        if not text:
            return None
        idx = self._supplier_filter.findText(text)
        return self._supplier_filter.itemData(idx) if idx >= 0 else None

    def refresh(self) -> None:
        date_from = self._date_from.date().toPython() if self._date_filter_check.isChecked() else None
        date_to = self._date_to.date().toPython() if self._date_filter_check.isChecked() else None
        try:
            purchases = self._service.list_purchases(
                self._actor,
                store_id=self._selected_store_id(),
                supplier_id=self._selected_supplier_id(),
                date_from=date_from,
                date_to=date_to,
            )
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Поставки", describe_error(exc))
            return
        self._table.setRowCount(len(purchases))
        for row, purchase in enumerate(purchases):
            self._table.setItem(row, 0, QTableWidgetItem(str(purchase.id)))
            self._table.setItem(
                row, 1, QTableWidgetItem(purchase.purchase_date.strftime("%d.%m.%Y %H:%M"))
            )
            self._table.setItem(row, 2, QTableWidgetItem(purchase.store.name))
            self._table.setItem(row, 3, QTableWidgetItem(purchase.supplier.name))
            self._table.setItem(row, 4, QTableWidgetItem(f"{purchase.total_amount:.2f}"))

    def _on_new_purchase(self) -> None:
        suppliers = self._supplier_service.list_suppliers()
        stores = self._store_service.list_stores(only_active=True)
        products = self._product_service.search(only_active=True)
        if not suppliers or not stores or not products:
            QMessageBox.information(
                self,
                "Новая поставка",
                "Для оформления поставки нужны хотя бы один поставщик, "
                "один активный магазин и один активный товар.",
            )
            return
        dialog = PurchaseDialog(suppliers, stores, products, self)
        if dialog.exec():
            try:
                items = [
                    PurchaseItemInput(product_id=i.product_id, quantity=i.quantity, price=i.price)
                    for i in dialog.items
                ]
                self._service.create_purchase(self._actor, dialog.supplier_id, dialog.store_id, items)
                self.refresh()
            except (AppError, SQLAlchemyError) as exc:
                QMessageBox.warning(self, "Поставка", describe_error(exc))