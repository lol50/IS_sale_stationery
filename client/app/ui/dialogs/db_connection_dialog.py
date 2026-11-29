from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.core.config import DatabaseSettings
from app.core.connection_profile import ConnectionProfile, save_profile
from app.core.crypto import encrypt_secret
from app.db.session import configure_engine
from app.services.connection_service import check_connection
from app.services.exceptions import AppError

_HINT_STYLE = "color: #6d6d6d;"


class DbConnectionDialog(QDialog):
    """Modal form with the database connection parameters.

    The password field accepts only an encrypted ``enc:v1:`` token issued by
    the administrator. On "Сохранить" the connection is checked, the profile
    is saved encrypted (DPAPI) and the application engine is reconfigured;
    the saved profile is then available as ``self.profile``.
    """

    def __init__(self, parent: QWidget | None = None, profile: ConnectionProfile | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Подключение к базе данных")
        self.setMinimumWidth(460)
        self.profile: ConnectionProfile | None = None
        # The saved token is never put back into the field: an empty field keeps it.
        self._saved_token = profile.password_token if profile else ""

        intro = QLabel("Укажите параметры подключения к серверу базы данных PostgreSQL.")
        intro.setWordWrap(True)

        self._host_edit = QLineEdit(profile.host if profile else os.getenv("DATABASE_HOST", "localhost"))
        self._port_spin = QSpinBox()
        self._port_spin.setRange(1, 65535)
        self._port_spin.setValue(profile.port if profile else int(os.getenv("DATABASE_PORT", "5432")))
        self._name_edit = QLineEdit(profile.name if profile else os.getenv("DATABASE_NAME", "stationery"))
        self._user_edit = QLineEdit(profile.user if profile else os.getenv("DATABASE_USER", "stationery"))

        self._password_edit = QLineEdit()
        self._password_edit.setEchoMode(QLineEdit.Password)
        self._password_edit.setPlaceholderText(
            "Сохранён (оставьте пустым, чтобы не менять)" if self._saved_token else "enc:v1:…"
        )
        encrypt_button = QPushButton("Зашифровать пароль…")
        encrypt_button.setAutoDefault(False)
        encrypt_button.clicked.connect(self._on_encrypt_password)
        password_row = QHBoxLayout()
        password_row.addWidget(self._password_edit, 1)
        password_row.addWidget(encrypt_button)

        form = QFormLayout()
        form.addRow("Сервер:", self._host_edit)
        form.addRow("Порт:", self._port_spin)
        form.addRow("База данных:", self._name_edit)
        form.addRow("Пользователь:", self._user_edit)
        form.addRow("Пароль (зашифр.):", password_row)

        hint = QLabel(
            "Вставьте зашифрованный пароль, выданный администратором. "
            "Обычный пароль не принимается."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet(_HINT_STYLE)

        check_button = QPushButton("Проверить подключение")
        check_button.setAutoDefault(False)
        check_button.clicked.connect(self._on_check)
        save_button = QPushButton("Сохранить")
        save_button.setDefault(True)
        save_button.clicked.connect(self._on_save)
        cancel_button = QPushButton("Отмена")
        cancel_button.setAutoDefault(False)
        cancel_button.clicked.connect(self.reject)

        buttons = QHBoxLayout()
        buttons.addWidget(check_button)
        buttons.addStretch(1)
        buttons.addWidget(save_button)
        buttons.addWidget(cancel_button)

        layout = QVBoxLayout()
        layout.addWidget(intro)
        layout.addSpacing(6)
        layout.addLayout(form)
        layout.addWidget(hint)
        layout.addSpacing(6)
        layout.addLayout(buttons)
        self.setLayout(layout)

    def _collect(self) -> tuple[ConnectionProfile, DatabaseSettings]:
        host = self._host_edit.text().strip()
        name = self._name_edit.text().strip()
        user = self._user_edit.text().strip()
        token = self._password_edit.text().strip() or self._saved_token
        if not host or not name or not user:
            raise AppError("Заполните поля «Сервер», «База данных» и «Пользователь».")
        if not token:
            raise AppError("Укажите зашифрованный пароль базы данных.")
        profile = ConnectionProfile(
            host=host, port=self._port_spin.value(), name=name, user=user, password_token=token
        )
        return profile, profile.to_settings()

    def _check(self) -> tuple[ConnectionProfile, DatabaseSettings] | None:
        try:
            profile, settings = self._collect()
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                check_connection(settings)
            finally:
                QApplication.restoreOverrideCursor()
            return profile, settings
        except AppError as exc:
            QMessageBox.warning(self, "Подключение к базе данных", str(exc))
            return None

    def _on_check(self) -> None:
        if self._check() is not None:
            QMessageBox.information(
                self, "Подключение к базе данных", "Подключение успешно установлено."
            )

    def _on_save(self) -> None:
        checked = self._check()
        if checked is None:
            return
        profile, settings = checked
        try:
            save_profile(profile)
        except OSError:
            QMessageBox.critical(
                self, "Подключение к базе данных", "Не удалось сохранить параметры подключения."
            )
            return
        configure_engine(settings)
        self.profile = profile
        self.accept()

    def _on_encrypt_password(self) -> None:
        dialog = EncryptPasswordDialog(self)
        if dialog.exec() == QDialog.Accepted and dialog.token:
            self._password_edit.setText(dialog.token)


class EncryptPasswordDialog(QDialog):
    """Turns the real database password into an ``enc:v1:`` token.

    Used by the administrator on first setup: the plain password is entered
    only here, is never stored, and the fields are wiped as soon as the token
    has been produced. The token can be copied and handed out to employees.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Шифрование пароля БД")
        self.setMinimumWidth(440)
        self.token = ""

        self._password_edit = QLineEdit()
        self._password_edit.setEchoMode(QLineEdit.Password)
        self._repeat_edit = QLineEdit()
        self._repeat_edit.setEchoMode(QLineEdit.Password)
        self._repeat_edit.returnPressed.connect(self._on_encrypt)

        encrypt_button = QPushButton("Зашифровать")
        encrypt_button.setAutoDefault(False)
        encrypt_button.clicked.connect(self._on_encrypt)

        self._token_edit = QLineEdit()
        self._token_edit.setReadOnly(True)
        self._token_edit.setPlaceholderText("Появится после шифрования")

        form = QFormLayout()
        form.addRow("Пароль БД:", self._password_edit)
        form.addRow("Повтор пароля:", self._repeat_edit)
        form.addRow("", encrypt_button)
        form.addRow("Зашифрованный пароль:", self._token_edit)

        hint = QLabel(
            "Передавайте сотрудникам только зашифрованный пароль. "
            "Исходный пароль не сохраняется."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet(_HINT_STYLE)

        self._copy_button = QPushButton("Копировать")
        self._copy_button.setAutoDefault(False)
        self._copy_button.clicked.connect(self._on_copy)
        self._copy_button.setStyleSheet("""
                    QPushButton {
                        background-color: #F2F4AB;
                        border: none;
                        border-radius: 4px;
                        padding: 6px 16px;
                        color: #000000;
                    }
                    QPushButton:hover {
                        background-color: #E5E896;
                    }
                    QPushButton:pressed {
                        background-color: #D8DB80;
                    }
                    QPushButton:disabled {
                        background-color: #E5E7EB;
                        color: #9CA3AF;
                    }
                """)

        self._use_button = QPushButton("Использовать")
        self._use_button.setAutoDefault(False)
        self._use_button.clicked.connect(self.accept)
        self._use_button.setStyleSheet("""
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
                   QPushButton:disabled {
                       background-color: #E5E7EB;
                       color: #9CA3AF;
                   }
               """)

        close_button = QPushButton("Закрыть")
        close_button.setAutoDefault(False)
        close_button.clicked.connect(self.reject)
        close_button.setStyleSheet("""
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

        self._copy_button.setEnabled(False)
        self._use_button.setEnabled(False)

        buttons = QHBoxLayout()
        buttons.addWidget(self._copy_button)
        buttons.addStretch(1)
        buttons.addWidget(self._use_button)
        buttons.addWidget(close_button)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addWidget(hint)
        layout.addSpacing(6)
        layout.addLayout(buttons)
        self.setLayout(layout)


    def _on_encrypt(self) -> None:
        password = self._password_edit.text()
        repeat = self._repeat_edit.text()
        self._password_edit.clear()
        self._repeat_edit.clear()
        if not password:
            QMessageBox.warning(self, "Шифрование пароля БД", "Введите пароль базы данных.")
            return
        if password != repeat:
            QMessageBox.warning(self, "Шифрование пароля БД", "Пароли не совпадают.")
            self._password_edit.setFocus()
            return
        try:
            self.token = encrypt_secret(password)
        except AppError as exc:
            QMessageBox.critical(self, "Шифрование пароля БД", str(exc))
            return
        self._token_edit.setText(self.token)
        self._token_edit.setCursorPosition(0)
        self._copy_button.setEnabled(True)
        self._use_button.setEnabled(True)

    def _on_copy(self) -> None:
        QGuiApplication.clipboard().setText(self.token)

    def done(self, result: int) -> None:
        self._password_edit.clear()
        self._repeat_edit.clear()
        super().done(result)
