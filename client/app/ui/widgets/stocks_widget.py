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


class StocksWidget(QWidget):
    def __init__(self, actor: CurrentUser, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._actor = actor
        self._service = StockService()
        self._store_service = StoreService()

        self._store_filter = QComboBox()
        if actor.is_admin:
            self._store_filter.addItem("Все магазины", userData=None)
            for store in self._store_service.list_stores():
                self._store_filter.addItem(store.name, userData=store.id)
            self._store_filter.currentIndexChanged.connect(self.refresh)
        else:
            own_store = next(
                (
                    s
                    for s in self._store_service.list_stores()
                    if s.id == actor.store_id
                ),
                None,
            )
            self._store_filter.addItem(
                own_store.name if own_store else "—", userData=actor.store_id
            )
            self._store_filter.setEnabled(False)

        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText("Поиск по товару...")
        self._search_edit.textChanged.connect(self.refresh)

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

        self.refresh()

    def refresh(self) -> None:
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
