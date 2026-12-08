from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.services.auth_service import CurrentUser
from sqlalchemy.exc import SQLAlchemyError

from app.services.exceptions import AppError, describe_error
from app.services.stock_service import StockService
from app.services.store_service import StoreService
from app.ui.widgets.searchable_combo import replace_options


class StocksWidget(QWidget):
    def __init__(self, actor: CurrentUser, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._actor = actor
        self._service = StockService()
        self._store_service = StoreService()

        self._store_filter = QComboBox()
        self._store_filter.setEnabled(actor.is_admin)
        self._store_filter.currentIndexChanged.connect(self._refresh_rows)

        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText("Поиск по товару...")
        self._search_edit.textChanged.connect(self._refresh_rows)

        self._table = QTableWidget(0, 3)
        self._table.setHorizontalHeaderLabels(["Магазин", "Товар", "Количество"])
        self._table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)

        refresh_button = QPushButton("Обновить")
        refresh_button.clicked.connect(self.refresh)

        filter_bar = QHBoxLayout()
        filter_bar.addWidget(self._store_filter)
        filter_bar.addWidget(self._search_edit)
        filter_bar.addWidget(refresh_button)

        layout = QVBoxLayout()
        layout.addLayout(filter_bar)
        layout.addWidget(self._table)
        self.setLayout(layout)

    def refresh(self) -> None:
        try:
            stores = self._store_service.list_stores()
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Остатки", describe_error(exc))
            return

        if self._actor.is_admin:
            options = [("Все магазины", None)] + [(store.name, store.id) for store in stores]
        else:
            store_id = self._actor.store_id
            name = next((store.name for store in stores if store.id == store_id), "—")
            options = [(name, store_id)]
        replace_options(self._store_filter, options)
        self._refresh_rows()

    def _refresh_rows(self) -> None:
        store_id = self._store_filter.currentData()
        text = self._search_edit.text().strip() or None
        try:
            stocks = self._service.list_stocks(
                self._actor, store_id=store_id, text=text
            )
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Остатки", describe_error(exc))
            return
        self._table.setRowCount(len(stocks))
        for row, stock in enumerate(stocks):
            self._table.setItem(row, 0, QTableWidgetItem(stock.store.name))
            self._table.setItem(row, 1, QTableWidgetItem(stock.product.name))
            self._table.setItem(row, 2, QTableWidgetItem(str(stock.quantity)))
