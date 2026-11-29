from __future__ import annotations

from decimal import Decimal
from typing import Sequence

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLineEdit,
    QWidget,
)

from app.models.category import Category
from app.models.product import Product


class ProductDialog(QDialog):
    def __init__(
        self,
        categories: Sequence[Category],
        parent: QWidget | None = None,
        product: Product | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Товар" if product is None else "Изменить товар")
        self.setMinimumWidth(380)

        self._name_edit = QLineEdit(product.name if product else "")
        self._sku_edit = QLineEdit(product.sku if product else "")

        self._category_combo = QComboBox()
        for category in categories:
            self._category_combo.addItem(category.name, userData=category.id)
        if product is not None:
            index = self._category_combo.findData(product.category_id)
            if index >= 0:
                self._category_combo.setCurrentIndex(index)

        self._price_spin = QDoubleSpinBox()
        self._price_spin.setRange(0.01, 1_000_000.0)
        self._price_spin.setDecimals(2)
        self._price_spin.setSuffix(" ₽")
        self._price_spin.setValue(float(product.price) if product else 1.0)

        self._unit_combo = QComboBox()
        self._unit_combo.setEditable(True)
        for unit in ["шт", "уп", "м", "кг", "л"]:
            self._unit_combo.addItem(unit)
        if product is not None:
            self._unit_combo.setCurrentText(product.unit)

        form = QFormLayout()
        form.addRow("Название:", self._name_edit)
        form.addRow("Артикул:", self._sku_edit)
        form.addRow("Категория:", self._category_combo)
        form.addRow("Цена:", self._price_spin)
        form.addRow("Ед. измерения:", self._unit_combo)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        ok_btn = buttons.button(QDialogButtonBox.Ok)

        if ok_btn:
            ok_btn.setText("ОК")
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

        self.setLayout(form)

    @property
    def name(self) -> str:
        return self._name_edit.text().strip()

    @property
    def sku(self) -> str:
        return self._sku_edit.text().strip()

    @property
    def category_id(self) -> int:
        return int(self._category_combo.currentData())

    @property
    def price(self) -> Decimal:
        return Decimal(str(self._price_spin.value()))

    @property
    def unit(self) -> str:
        return self._unit_combo.currentText().strip()
