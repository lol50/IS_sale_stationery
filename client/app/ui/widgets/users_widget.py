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

from app.models.enums import UserRole
from app.services.auth_service import CurrentUser
from sqlalchemy.exc import SQLAlchemyError

from app.services.exceptions import AppError, describe_error
from app.services.store_service import StoreService
from app.services.user_service import UserService
from app.ui.dialogs.user_dialog import UserDialog

_ROLE_LABELS = {UserRole.ADMIN: "Администратор", UserRole.EMPLOYEE: "Сотрудник"}


class UsersWidget(QWidget):
    def __init__(self, actor: CurrentUser, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._actor = actor
        self._service = UserService()
        self._store_service = StoreService()
        self._users: list = []

        self._table = QTableWidget(0, 6)
        self._table.setHorizontalHeaderLabels(
            ["ID", "ФИО", "Логин", "Роль", "Магазин", "Активен"]
        )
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
            self._users = list(self._service.list_users())
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Сотрудники", describe_error(exc))
            return
        self._table.setRowCount(len(self._users))
        for row, user in enumerate(self._users):
            self._table.setItem(row, 0, QTableWidgetItem(str(user.id)))
            self._table.setItem(row, 1, QTableWidgetItem(user.full_name))
            self._table.setItem(row, 2, QTableWidgetItem(user.login))
            self._table.setItem(row, 3, QTableWidgetItem(_ROLE_LABELS[user.role]))
            self._table.setItem(
                row, 4, QTableWidgetItem(user.store.name if user.store else "—")
            )
            self._table.setItem(row, 5, QTableWidgetItem("Да" if user.is_active else "Нет"))

    def _selected(self):
        row = self._table.currentRow()
        if row < 0:
            return None
        user_id = int(self._table.item(row, 0).text())
        return next(u for u in self._users if u.id == user_id)

    def _stores_for_dialog(self, current_store_id: int | None = None):
        return [
            store for store in self._store_service.list_stores()
            if store.is_active or store.id == current_store_id
        ]

    def _on_add(self) -> None:
        try:
            stores = self._stores_for_dialog()
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Сотрудник", describe_error(exc))
            return
        dialog = UserDialog(stores, self)
        if dialog.exec():
            try:
                self._service.create(
                    self._actor,
                    dialog.full_name,
                    dialog.login,
                    dialog.password,
                    dialog.role,
                    dialog.store_id,
                )
                self.refresh()
            except (AppError, SQLAlchemyError) as exc:
                QMessageBox.warning(self, "Сотрудник", describe_error(exc))

    def _on_edit(self) -> None:
        user = self._selected()
        if user is None:
            QMessageBox.information(self, "Сотрудник", "Выберите сотрудника в таблице.")
            return
        try:
            stores = self._stores_for_dialog(user.store_id)
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Сотрудник", describe_error(exc))
            return
        dialog = UserDialog(stores, self, user=user)
        if dialog.exec():
            try:
                self._service.update(
                    self._actor,
                    user.id,
                    dialog.full_name,
                    dialog.role,
                    dialog.store_id,
                    new_password=dialog.password or None,
                )
                self.refresh()
            except (AppError, SQLAlchemyError) as exc:
                QMessageBox.warning(self, "Сотрудник", describe_error(exc))

    def _on_toggle_active(self) -> None:
        user = self._selected()
        if user is None:
            QMessageBox.information(self, "Сотрудник", "Выберите сотрудника в таблице.")
            return
        try:
            self._service.set_active(self._actor, user.id, not user.is_active)
            self.refresh()
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Сотрудник", describe_error(exc))