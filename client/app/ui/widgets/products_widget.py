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
from app.services.category_service import CategoryService
from sqlalchemy.exc import SQLAlchemyError

from app.services.exceptions import AppError, describe_error
from app.services.product_service import ProductService
from app.ui.dialogs.product_dialog import ProductDialog
from app.ui.widgets.searchable_combo import make_searchable  # <-- Добавлен импорт


class ProductsWidget(QWidget):
    def __init__(self, actor: CurrentUser, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._actor = actor
        self._service = ProductService()
        self._category_service = CategoryService()
        self._products: list = []
        self._categories: list = []

        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText("Поиск по названию или артикулу...")
        self._search_edit.textChanged.connect(self.refresh)

        self._category_filter = QComboBox()
        # Делаем комбобокс редактируемым с автодополнением
        make_searchable(self._category_filter, placeholder="Все категории (поиск)...")

        # Подключаем сигналы: выбор из списка и ручной ввод
        self._category_filter.currentIndexChanged.connect(self.refresh)
        if self._category_filter.lineEdit():
            self._category_filter.lineEdit().textChanged.connect(self._on_category_text_changed)

        self._table = QTableWidget(0, 6)
        self._table.setHorizontalHeaderLabels(
            ["ID", "Название", "Артикул", "Категория", "Цена", "Активен"]
        )
        self._table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)

        self._add_button = QPushButton("Добавить")
        self._add_button.setStyleSheet("""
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

        self._edit_button = QPushButton("Изменить")
        self._edit_button.setStyleSheet("""
            QPushButton {
                background-color: #F2F4AB;
                border: none;
                border-radius: 4px;
                padding: 6px 16px;
                color: #000000;
            }
            QPushButton:hover { background-color: #E8EB8F; }
            QPushButton:pressed { background-color: #DEE173; }
        """)

        self._toggle_button = QPushButton("Активировать/Деактивировать")
        self._toggle_button.setStyleSheet("""
            QPushButton {
                background-color: #F8BBBB;
                border: none;
                border-radius: 4px;
                padding: 6px 16px;
                color: #000000;
            }
            QPushButton:hover { background-color: #F2A5A5; }
            QPushButton:pressed { background-color: #EB8F8F; }
        """)

        refresh_button = QPushButton("Обновить")

        self._add_button.clicked.connect(self._on_add)
        self._edit_button.clicked.connect(self._on_edit)
        self._toggle_button.clicked.connect(self._on_toggle_active)
        refresh_button.clicked.connect(self.refresh)

        if not actor.is_admin:
            self._add_button.hide()
            self._edit_button.hide()
            self._toggle_button.hide()

        filter_bar = QHBoxLayout()
        filter_bar.addWidget(self._search_edit)
        filter_bar.addWidget(self._category_filter)

        toolbar = QHBoxLayout()
        toolbar.addWidget(self._add_button)
        toolbar.addWidget(self._edit_button)
        toolbar.addWidget(self._toggle_button)
        toolbar.addWidget(refresh_button)
        toolbar.addStretch()

        layout = QVBoxLayout()
        layout.addLayout(filter_bar)
        layout.addLayout(toolbar)
        layout.addWidget(self._table)
        self.setLayout(layout)

        self._reload_categories()
        self.refresh()

    def _on_category_text_changed(self, text: str) -> None:
        """Обновляет таблицу при ручном вводе в поле категории."""
        # Если введен точный текст из списка, сработает currentIndexChanged,
        # но для свободного ввода (частичного совпадения) обновляем принудительно.
        self.refresh()

    def _reload_categories(self) -> None:
        self._categories = list(self._category_service.list_categories())
        self._category_filter.blockSignals(True)
        self._category_filter.clear()
        self._category_filter.addItem("Все категории", userData=None)
        for category in self._categories:
            self._category_filter.addItem(category.name, userData=category.id)
        self._category_filter.blockSignals(False)

    def refresh(self) -> None:
        text = self._search_edit.text().strip() or None

        # Получаем ID категории. Если введено название вручную, ищем совпадение.
        category_id = self._category_filter.currentData()
        if category_id is None:
            # Пытаемся найти категорию по введенному тексту (если есть редактирование)
            current_text = self._category_filter.currentText().strip()
            if current_text and current_text != "Все категории":
                # Ищем точное совпадение по названию
                for cat in self._categories:
                    if cat.name == current_text:
                        category_id = cat.id
                        break
                # Если точного совпадения нет, можно искать по подстроке (опционально)
                if category_id is None:
                    for cat in self._categories:
                        if current_text.lower() in cat.name.lower():
                            category_id = cat.id
                            break

        only_active = not self._actor.is_admin
        self._products = list(
            self._service.search(text=text, category_id=category_id, only_active=only_active)
        )
        self._table.setRowCount(len(self._products))
        for row, product in enumerate(self._products):
            self._table.setItem(row, 0, QTableWidgetItem(str(product.id)))
            self._table.setItem(row, 1, QTableWidgetItem(product.name))
            self._table.setItem(row, 2, QTableWidgetItem(product.sku))
            self._table.setItem(row, 3, QTableWidgetItem(product.category.name))
            self._table.setItem(row, 4, QTableWidgetItem(f"{product.price:.2f}"))
            self._table.setItem(row, 5, QTableWidgetItem("Да" if product.is_active else "Нет"))

    def _selected(self):
        row = self._table.currentRow()
        if row < 0:
            return None
        product_id = int(self._table.item(row, 0).text())
        return next(p for p in self._products if p.id == product_id)

    def _on_add(self) -> None:
        if not self._categories:
            QMessageBox.information(self, "Товар", "Сначала создайте хотя бы одну категорию.")
            return
        dialog = ProductDialog(self._categories, self)
        if dialog.exec():
            try:
                self._service.create(
                    self._actor, dialog.name, dialog.sku, dialog.category_id, dialog.price, dialog.unit
                )
                self.refresh()
            except (AppError, SQLAlchemyError) as exc:
                QMessageBox.warning(self, "Товар", describe_error(exc))

    def _on_edit(self) -> None:
        product = self._selected()
        if product is None:
            QMessageBox.information(self, "Товар", "Выберите товар в таблице.")
            return
        dialog = ProductDialog(self._categories, self, product=product)
        if dialog.exec():
            try:
                self._service.update(
                    self._actor,
                    product.id,
                    dialog.name,
                    dialog.sku,
                    dialog.category_id,
                    dialog.price,
                    dialog.unit,
                )
                self.refresh()
            except (AppError, SQLAlchemyError) as exc:
                QMessageBox.warning(self, "Товар", describe_error(exc))

    def _on_toggle_active(self) -> None:
        product = self._selected()
        if product is None:
            QMessageBox.information(self, "Товар", "Выберите товар в таблице.")
            return
        try:
            self._service.set_active(self._actor, product.id, not product.is_active)
            self.refresh()
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Товар", describe_error(exc))