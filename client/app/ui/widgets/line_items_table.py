"""Reusable "line items" table shared by the sale and purchase dialogs.

Each row lets the user pick a product and a quantity; the price column is
either fixed to the product's current catalog price (sales) or freely
editable (purchases, where the purchase price can differ from the retail
price). The widget keeps line sums and the grand total in sync.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.models.product import Product
from app.ui.widgets.searchable_combo import make_searchable

_COLUMNS = ["Товар", "Количество", "Цена", "Сумма", ""]


@dataclass(frozen=True)
class LineItem:
    product_id: int
    quantity: int
    price: Decimal


class LineItemsTable(QWidget):
    totalChanged = Signal(object)  # emits Decimal

    def __init__(
        self, products: Sequence[Product], *, price_editable: bool, parent=None
    ) -> None:
        super().__init__(parent)
        self._products = list(products)
        self._price_editable = price_editable

        self._table = QTableWidget(0, len(_COLUMNS))
        self._table.setHorizontalHeaderLabels(_COLUMNS)
        self._table.horizontalHeader().setStretchLastSection(False)
        self._table.setColumnWidth(0, 260)
        self._table.setColumnWidth(4, 30)

        add_button = QPushButton("Добавить позицию")
        add_button.setObjectName("addItemButton")
        add_button.setStyleSheet("""
                    QPushButton {
                        background-color: #F2F4AB;
                        border: none;
                        border-radius: 4px;
                        padding: 6px 16px;
                        color: #000000;
                    }
                    QPushButton:hover {
                        background-color: #E8EB8F;
                    }
                    QPushButton:pressed {
                        background-color: #DEE173;
                    }
                """)
        add_button.clicked.connect(self.add_row)

        self._total_label = QLabel("Итого: 0.00 ₽")

        top_bar = QHBoxLayout()
        top_bar.addWidget(add_button)
        top_bar.addStretch()
        top_bar.addWidget(self._total_label)

        layout = QVBoxLayout()
        layout.addLayout(top_bar)
        layout.addWidget(self._table)
        self.setLayout(layout)

    def add_row(self) -> None:
        if not self._products:
            return
        row = self._table.rowCount()
        self._table.insertRow(row)

        product_combo = QComboBox()
        for product in self._products:
            product_combo.addItem(
                f"{product.name} ({product.sku})", userData=product.id
            )
        make_searchable(product_combo, placeholder="Введите артикул или название...")
        product_combo.activated.connect(
            lambda _=None, c=product_combo: self._on_product_picked(c)
        )
        if product_combo.completer() is not None:
            product_combo.completer().activated.connect(
                lambda _=None, c=product_combo: self._on_product_picked(c)
            )
        self._table.setCellWidget(row, 0, product_combo)

        quantity_spin = QSpinBox()
        quantity_spin.setRange(1, 1_000_000)
        quantity_spin.valueChanged.connect(lambda _=None: self._recalculate())
        self._table.setCellWidget(row, 1, quantity_spin)

        price_spin = QDoubleSpinBox()
        price_spin.setRange(0.01, 1_000_000.0)
        price_spin.setDecimals(2)
        price_spin.setEnabled(self._price_editable)
        price_spin.valueChanged.connect(lambda _=None: self._recalculate())
        self._table.setCellWidget(row, 2, price_spin)

        sum_item = QTableWidgetItem("0.00")
        sum_item.setFlags(sum_item.flags() & ~Qt.ItemIsEditable)
        self._table.setItem(row, 3, sum_item)

        remove_button = QPushButton("✕")
        remove_button.setFixedWidth(28)
        remove_button.clicked.connect(lambda: self._remove_row(remove_button))
        self._table.setCellWidget(row, 4, remove_button)

        self._recalculate()

    def _find_row_by_combo(self, combo: QComboBox) -> int:
        for row in range(self._table.rowCount()):
            if self._table.cellWidget(row, 0) is combo:
                return row
        return -1

    def _on_product_picked(self, combo: QComboBox) -> None:
        row = self._find_row_by_combo(combo)
        if row >= 0:
            self._sync_price_from_product(row)
            self._recalculate()

    def _remove_row(self, button: QPushButton) -> None:
        for row in range(self._table.rowCount()):
            if self._table.cellWidget(row, 4) is button:
                self._table.removeRow(row)
                break
        self._recalculate()

    def _sync_price_from_product(self, row: int) -> None:
        product_combo: QComboBox = self._table.cellWidget(row, 0)
        price_spin: QDoubleSpinBox = self._table.cellWidget(row, 2)
        idx = product_combo.findText(product_combo.currentText())
        if idx < 0:
            return
        product_id = product_combo.itemData(idx)
        product = next((p for p in self._products if p.id == product_id), None)
        if product is not None:
            price_spin.blockSignals(True)
            price_spin.setValue(float(product.price))
            price_spin.blockSignals(False)

    def _recalculate(self) -> None:
        total = Decimal("0")
        for row in range(self._table.rowCount()):
            quantity_spin: QSpinBox = self._table.cellWidget(row, 1)
            price_spin: QDoubleSpinBox = self._table.cellWidget(row, 2)
            line_total = Decimal(str(price_spin.value())) * quantity_spin.value()
            self._table.item(row, 3).setText(f"{line_total:.2f}")
            total += line_total
        self._total_label.setText(f"Итого: {total:.2f} ₽")
        self.totalChanged.emit(total)

    def has_invalid_items(self) -> bool:
        """Возвращает True, если хотя бы в одной строке товар не выбран из списка."""
        for row in range(self._table.rowCount()):
            product_combo: QComboBox = self._table.cellWidget(row, 0)
            if product_combo.findText(product_combo.currentText()) < 0:
                return True
        return False

    def items(self) -> list[LineItem]:
        result = []
        for row in range(self._table.rowCount()):
            product_combo: QComboBox = self._table.cellWidget(row, 0)
            quantity_spin: QSpinBox = self._table.cellWidget(row, 1)
            price_spin: QDoubleSpinBox = self._table.cellWidget(row, 2)
            idx = product_combo.findText(product_combo.currentText())
            product_id = product_combo.itemData(idx)
            result.append(
                LineItem(
                    product_id=product_id,
                    quantity=quantity_spin.value(),
                    price=Decimal(str(price_spin.value())),
                )
            )
        return result

    def row_count(self) -> int:
        return self._table.rowCount()
