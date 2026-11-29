from __future__ import annotations

from typing import Sequence

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QWidget,
)

from app.models.enums import UserRole
from app.models.store import Store
from app.models.user import User


class UserDialog(QDialog):
    def __init__(
        self,
        stores: Sequence[Store],
        parent: QWidget | None = None,
        user: User | None = None,
    ) -> None:
        super().__init__(parent)
        self._is_edit = user is not None
        self.setWindowTitle("Сотрудник" if user is None else "Изменить сотрудника")
        self.setMinimumWidth(380)

        self._full_name_edit = QLineEdit(user.full_name if user else "")

        self._login_edit = QLineEdit(user.login if user else "")
        self._login_edit.setEnabled(not self._is_edit)

        self._password_edit = QLineEdit()
        self._password_edit.setEchoMode(QLineEdit.Password)
        self._password_edit.setPlaceholderText(
            "Оставьте пустым, чтобы не менять" if self._is_edit else ""
        )

        self._role_combo = QComboBox()
        self._role_combo.addItem("Администратор", userData=UserRole.ADMIN)
        self._role_combo.addItem("Сотрудник", userData=UserRole.EMPLOYEE)
        if user is not None:
            index = self._role_combo.findData(user.role)
            self._role_combo.setCurrentIndex(max(index, 0))

        self._store_combo = QComboBox()
        self._store_combo.addItem("—", userData=None)
        for store in stores:
            self._store_combo.addItem(store.name, userData=store.id)
        if user is not None and user.store_id is not None:
            index = self._store_combo.findData(user.store_id)
            if index >= 0:
                self._store_combo.setCurrentIndex(index)

        self._role_combo.currentIndexChanged.connect(self._update_store_enabled)
        self._update_store_enabled()

        form = QFormLayout()
        form.addRow("ФИО:", self._full_name_edit)
        form.addRow("Логин:", self._login_edit)
        form.addRow(
            "Пароль:" if not self._is_edit else "Новый пароль:", self._password_edit
        )
        form.addRow("Роль:", self._role_combo)
        form.addRow("Магазин:", self._store_combo)
        if not stores:
            form.addRow(QLabel("Нет ни одного активного магазина."))

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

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

        self.setLayout(form)

    def _update_store_enabled(self) -> None:
        is_employee = self._role_combo.currentData() == UserRole.EMPLOYEE
        self._store_combo.setEnabled(is_employee)

    @property
    def full_name(self) -> str:
        return self._full_name_edit.text().strip()

    @property
    def login(self) -> str:
        return self._login_edit.text().strip()

    @property
    def password(self) -> str:
        return self._password_edit.text()

    @property
    def role(self) -> UserRole:
        return self._role_combo.currentData()

    @property
    def store_id(self) -> int | None:
        return self._store_combo.currentData()
