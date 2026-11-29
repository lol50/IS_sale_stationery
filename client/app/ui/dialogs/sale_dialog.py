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
from app.services.auth_service import CurrentUser
from app.ui.widgets.line_items_table import LineItemsTable
from app.ui.widgets.searchable_combo import make_searchable


class SaleDialog(QDialog):
    """Checkout dialog: pick a store (fixed for employees) and add product lines."""

    def __init__(
        self,
        actor: CurrentUser,
        stores: Sequence[Store],
        products: Sequence[Product],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Новая продажа")
        self.resize(640, 420)

        self._store_combo = QComboBox()
        for store in stores:
            label = f"{store.name} ({store.address})" if getattr(store, "address", None) else store.name
            self._store_combo.addItem(label, userData=store.id)

        if not actor.is_admin:
            index = self._store_combo.findData(actor.store_id)
            if index >= 0:
                self._store_combo.setCurrentIndex(index)
            self._store_combo.setEnabled(False)
        else:
            make_searchable(self._store_combo, placeholder="Введите название или адрес магазина...")

        self._items_table = LineItemsTable(products, price_editable=False)

        form = QFormLayout()
        form.addRow("Магазин:", self._store_combo)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Оформить продажу")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)

        ok_btn = buttons.button(QDialogButtonBox.Ok)
        if ok_btn:
            ok_btn.setText("Оформить продажу")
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
        if self._store_combo.findText(self._store_combo.currentText()) < 0:
            QMessageBox.warning(self, "Продажа", "Выберите магазин из списка.")
            return
        if self._items_table.row_count() == 0:
            QMessageBox.warning(self, "Продажа", "Добавьте хотя бы одну позицию.")
            return
        if self._items_table.has_invalid_items():
            QMessageBox.warning(self, "Продажа", "Выберите товар из списка в каждой строке.")
            return
        self.accept()

    @property
    def store_id(self) -> int:
        idx = self._store_combo.findText(self._store_combo.currentText())
        return int(self._store_combo.itemData(idx))

    @property
    def items(self):
        return self._items_table.items()
