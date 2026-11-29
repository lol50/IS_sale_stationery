from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from sqlalchemy.exc import SQLAlchemyError

from app.core.connection_profile import load_profile
from app.services.auth_service import AuthService, CurrentUser
from app.services.exceptions import AppError
from app.ui.dialogs.db_connection_dialog import DbConnectionDialog


class LoginWindow(QDialog):
    """Modal login form shown at application startup.

    On success, `self.current_user` holds the authenticated `CurrentUser` and
    the dialog is accepted; `main.py` then opens the main window.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Вход в систему")
        self.setMinimumWidth(340)
        self.current_user: CurrentUser | None = None
        self._auth_service = AuthService()

        title = QLabel("ИС сети магазинов канцтоваров")
        title.setAlignment(Qt.AlignCenter)
        title_font = title.font()
        title_font.setBold(True)
        title_font.setPointSize(title_font.pointSize() + 2)
        title.setFont(title_font)

        self._login_edit = QLineEdit()
        self._login_edit.setPlaceholderText("Логин")

        self._password_edit = QLineEdit()
        self._password_edit.setPlaceholderText("Пароль")
        self._password_edit.setEchoMode(QLineEdit.Password)
        self._password_edit.returnPressed.connect(self._on_login)

        login_button = QPushButton("Войти")
        login_button.setDefault(True)
        login_button.clicked.connect(self._on_login)
        login_button.setStyleSheet("""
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

        connection_button = QPushButton("Подключение к БД…")
        connection_button.setAutoDefault(False)
        connection_button.clicked.connect(self._open_connection_settings)
        connection_button.setStyleSheet("""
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

        form = QFormLayout()
        form.addRow("Логин:", self._login_edit)
        form.addRow("Пароль:", self._password_edit)

        layout = QVBoxLayout()
        layout.addWidget(title)
        layout.addSpacing(10)
        layout.addLayout(form)
        layout.addWidget(login_button)
        layout.addWidget(connection_button)
        self.setLayout(layout)

    def _open_connection_settings(self) -> None:
        DbConnectionDialog(self, load_profile()).exec()

    def _on_login(self) -> None:
        try:
            self.current_user = self._auth_service.login(
                self._login_edit.text(), self._password_edit.text()
            )
            self.accept()
        except AppError as exc:
            QMessageBox.critical(self, "Ошибка входа", str(exc))
            self._password_edit.clear()
            self._password_edit.setFocus()
        except SQLAlchemyError:
            answer = QMessageBox.question(
                self,
                "Ошибка подключения",
                "Не удалось подключиться к базе данных PostgreSQL.\n"
                "Открыть настройки подключения?",
            )
            if answer == QMessageBox.Yes:
                self._open_connection_settings()