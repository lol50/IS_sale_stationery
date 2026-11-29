from __future__ import annotations

from typing import Sequence

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from app.models.product import Product
from app.models.store import Store
from app.models.supplier import Supplier
from app.ui.widgets.line_items_table import LineItemsTable
from app.ui.widgets.searchable_combo import make_searchable


class PurchaseDialog(QDialog):
    """Goods-receipt entry dialog: pick supplier, store, and add product lines."""

    def __init__(
        self,
        suppliers: Sequence[Supplier],
        stores: Sequence[Store],
        products: Sequence[Product],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Новая поставка")
        self.resize(640, 420)

        self._supplier_combo = QComboBox()
        for supplier in suppliers:
            self._supplier_combo.addItem(supplier.name, userData=supplier.id)
        make_searchable(self._supplier_combo, placeholder="Введите название поставщика...")

        self._store_combo = QComboBox()
        for store in stores:
            label = f"{store.name} ({store.address})" if getattr(store, "address", None) else store.name
            self._store_combo.addItem(label, userData=store.id)
        make_searchable(self._store_combo, placeholder="Введите название или адрес магазина...")

        self._items_table = LineItemsTable(products, price_editable=True)

        form = QFormLayout()
        form.addRow("Поставщик:", self._supplier_combo)
        form.addRow("Магазин:", self._store_combo)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Оформить поставку")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)

        ok_btn = buttons.button(QDialogButtonBox.Ok)
        if ok_btn:
            ok_btn.setText("Оформить поставку")
            ok_btn.setStyleSheet("""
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

        # Настройка кнопки Отмена
        cancel_btn = buttons.button(QDialogButtonBox.Cancel)
        if cancel_btn:
            cancel_btn.setText("Отмена")
            cancel_btn.setStyleSheet("""
                        QPushButton {
                            background-color: #F8BBBB;
                            border: none;
                            border-radius: 4px;
                            padding: 6px 16px;
                            color: #000000;
                        }
                        QPushButton:hover {
                            background-color: #F2A5A5;
                        }
                        QPushButton:pressed {
                            background-color: #EB8F8F;
                        }
                    """)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addWidget(self._items_table)
        layout.addWidget(buttons)
        self.setLayout(layout)

    def _on_accept(self) -> None:
        if self._supplier_combo.findText(self._supplier_combo.currentText()) < 0:
            QMessageBox.warning(self, "Поставка", "Выберите поставщика из списка.")
            return
        if self._store_combo.findText(self._store_combo.currentText()) < 0:
            QMessageBox.warning(self, "Поставка", "Выберите магазин из списка.")
            return
        if self._items_table.row_count() == 0:
            QMessageBox.warning(self, "Поставка", "Добавьте хотя бы одну позицию.")
            return
        if self._items_table.has_invalid_items():
            QMessageBox.warning(self, "Поставка", "Выберите товар из списка в каждой строке.")
            return
        self.accept()

    @property
    def supplier_id(self) -> int:
        idx = self._supplier_combo.findText(self._supplier_combo.currentText())
        return int(self._supplier_combo.itemData(idx))

    @property
    def store_id(self) -> int:
        idx = self._store_combo.findText(self._store_combo.currentText())
        return int(self._store_combo.itemData(idx))

    @property
    def items(self):
        return self._items_table.items()
