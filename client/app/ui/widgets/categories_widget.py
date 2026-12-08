from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout,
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
from app.ui.dialogs.category_dialog import CategoryDialog


class CategoriesWidget(QWidget):
    def __init__(self, actor: CurrentUser, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._actor = actor
        self._service = CategoryService()
        self._categories: list = []

        self._table = QTableWidget(0, 2)
        self._table.setHorizontalHeaderLabels(["ID", "Название"])
        self._table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)

        add_button = QPushButton("Добавить")
        add_button.setStyleSheet("""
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

        edit_button = QPushButton("Изменить")
        edit_button.setStyleSheet("""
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

        delete_button = QPushButton("Удалить")
        delete_button.setStyleSheet("""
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

        add_button.clicked.connect(self._on_add)
        edit_button.clicked.connect(self._on_edit)
        delete_button.clicked.connect(self._on_delete)
        refresh_button.clicked.connect(self.refresh)

        toolbar = QHBoxLayout()
        for button in (add_button, edit_button, delete_button, refresh_button):
            toolbar.addWidget(button)
        toolbar.addStretch()

        layout = QVBoxLayout()
        layout.addLayout(toolbar)
        layout.addWidget(self._table)
        self.setLayout(layout)

    def refresh(self) -> None:
        try:
            self._categories = list(self._service.list_categories())
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Категории", describe_error(exc))
            return
        self._table.setRowCount(len(self._categories))
        for row, category in enumerate(self._categories):
            self._table.setItem(row, 0, QTableWidgetItem(str(category.id)))
            self._table.setItem(row, 1, QTableWidgetItem(category.name))

    def _selected_id(self) -> int | None:
        row = self._table.currentRow()
        if row < 0:
            return None
        return int(self._table.item(row, 0).text())

    def _on_add(self) -> None:
        dialog = CategoryDialog(self)
        if dialog.exec():
            try:
                self._service.create(self._actor, dialog.name)
                self.refresh()
            except (AppError, SQLAlchemyError) as exc:
                QMessageBox.warning(self, "Категория", describe_error(exc))

    def _on_edit(self) -> None:
        category_id = self._selected_id()
        if category_id is None:
            QMessageBox.information(self, "Категория", "Выберите категорию в таблице.")
            return
        category = next(c for c in self._categories if c.id == category_id)
        dialog = CategoryDialog(self, category=category)
        if dialog.exec():
            try:
                self._service.update(self._actor, category_id, dialog.name)
                self.refresh()
            except (AppError, SQLAlchemyError) as exc:
                QMessageBox.warning(self, "Категория", describe_error(exc))

    def _on_delete(self) -> None:
        category_id = self._selected_id()
        if category_id is None:
            QMessageBox.information(self, "Категория", "Выберите категорию в таблице.")
            return
        confirm = QMessageBox.question(
            self, "Удаление категории", "Удалить выбранную категорию?"
        )
        if confirm != QMessageBox.Yes:
            return
        try:
            self._service.delete(self._actor, category_id)
            self.refresh()
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Категория", describe_error(exc))