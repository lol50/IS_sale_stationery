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
from sqlalchemy.exc import SQLAlchemyError

from app.services.exceptions import AppError, describe_error
from app.services.store_service import StoreService
from app.ui.dialogs.store_dialog import StoreDialog


class StoresWidget(QWidget):
    def __init__(self, actor: CurrentUser, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._actor = actor
        self._service = StoreService()
        self._stores: list = []

        self._table = QTableWidget(0, 4)
        self._table.setHorizontalHeaderLabels(["ID", "Название", "Адрес", "Активен"])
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

        self._toggle_button = QPushButton("Деактивировать/Активировать")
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

        add_button.clicked.connect(self._on_add)
        edit_button.clicked.connect(self._on_edit)
        self._toggle_button.clicked.connect(self._on_toggle_active)
        refresh_button.clicked.connect(self.refresh)

        toolbar = QHBoxLayout()
        for button in (add_button, edit_button, self._toggle_button, refresh_button):
            toolbar.addWidget(button)
        toolbar.addStretch()

        layout = QVBoxLayout()
        layout.addLayout(toolbar)
        layout.addWidget(self._table)
        self.setLayout(layout)

    def refresh(self) -> None:
        try:
            self._stores = list(self._service.list_stores())
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Магазины", describe_error(exc))
            return
        self._table.setRowCount(len(self._stores))
        for row, store in enumerate(self._stores):
            self._table.setItem(row, 0, QTableWidgetItem(str(store.id)))
            self._table.setItem(row, 1, QTableWidgetItem(store.name))
            self._table.setItem(row, 2, QTableWidgetItem(store.address))
            self._table.setItem(row, 3, QTableWidgetItem("Да" if store.is_active else "Нет"))

    def _selected(self):
        row = self._table.currentRow()
        if row < 0:
            return None
        store_id = int(self._table.item(row, 0).text())
        return next(s for s in self._stores if s.id == store_id)

    def _on_add(self) -> None:
        dialog = StoreDialog(self)
        if dialog.exec():
            try:
                self._service.create(self._actor, dialog.name, dialog.address)
                self.refresh()
            except (AppError, SQLAlchemyError) as exc:
                QMessageBox.warning(self, "Магазин", describe_error(exc))

    def _on_edit(self) -> None:
        store = self._selected()
        if store is None:
            QMessageBox.information(self, "Магазин", "Выберите магазин в таблице.")
            return
        dialog = StoreDialog(self, store=store)
        if dialog.exec():
            try:
                self._service.update(self._actor, store.id, dialog.name, dialog.address)
                self.refresh()
            except (AppError, SQLAlchemyError) as exc:
                QMessageBox.warning(self, "Магазин", describe_error(exc))

    def _on_toggle_active(self) -> None:
        store = self._selected()
        if store is None:
            QMessageBox.information(self, "Магазин", "Выберите магазин в таблице.")
            return
        try:
            self._service.set_active(self._actor, store.id, not store.is_active)
            self.refresh()
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Магазин", describe_error(exc))