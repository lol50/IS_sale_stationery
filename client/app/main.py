"""Entry point of the thick PySide6 client.

Configures the database connection first (asking for it in the
"Подключение к базе данных" dialog when no valid saved profile exists), then
shows the login dialog; on success opens the main window. Any
exception that reaches this top level (typically a lost DB connection) is
shown as a message box instead of crashing with a raw traceback.
"""

from __future__ import annotations

import sys

from PySide6.QtCore import QEvent, QLibraryInfo, QLocale, QObject, QTimer, QTranslator
from PySide6.QtWidgets import QApplication, QDialog, QHeaderView, QMessageBox, QTableWidget
from sqlalchemy.exc import SQLAlchemyError

from app.core.connection_profile import load_profile
from app.db.session import configure_engine
from app.services.exceptions import AppError
from app.ui.dialogs.db_connection_dialog import DbConnectionDialog
from app.ui.windows.login_window import LoginWindow
from app.ui.windows.main_window import MainWindow


class _AutoResizeTablesFilter(QObject):
    """Автоматически подгоняет ширину столбцов под текст во всех таблицах приложения."""

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if isinstance(obj, QTableWidget) and event.type() in (
            QEvent.Type.Show,
            QEvent.Type.Resize,
            QEvent.Type.LayoutRequest,
        ):
            QTimer.singleShot(0, lambda t=obj: self._fit_columns(t))
        return super().eventFilter(obj, event)

    @staticmethod
    def _fit_columns(table: QTableWidget) -> None:
        if table.columnCount() == 0:
            return
        header = table.horizontalHeader()
        # Разрешаем пользователю менять ширину вручную, но сначала подгоняем под содержимое
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        table.resizeColumnsToContents()

        # Если общая ширина колонок меньше ширины самой таблицы — распределяем остаток пропорционально
        total_content_width = sum(table.columnWidth(c) for c in range(table.columnCount()))
        available_width = table.viewport().width()
        if 0 < total_content_width < available_width:
            extra = available_width - total_content_width
            per_col = extra // table.columnCount()
            for col in range(table.columnCount()):
                table.setColumnWidth(col, table.columnWidth(col) + per_col)


def _install_russian_translation(app: QApplication) -> None:
    """Translates Qt's standard widgets (OK/Cancel/Yes/No, calendar) into Russian.

    Uses the qtbase_ru.qm shipped with PySide6; if it is missing the UI simply
    stays in English.
    """
    locale = QLocale(QLocale.Russian, QLocale.Russia)
    QLocale.setDefault(locale)
    translator = QTranslator(app)
    translations_dir = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if translator.load(locale, "qtbase", "_", translations_dir):
        app.installTranslator(translator)


def _configure_database() -> bool:
    """Applies the saved connection profile, or asks for one. False if the user cancelled."""
    profile = load_profile()
    if profile is not None:
        try:
            configure_engine(profile.to_settings())
            return True
        except AppError as exc:
            QMessageBox.warning(
                None,
                "Подключение к базе данных",
                f"{exc}\nУкажите параметры подключения заново.",
            )
    return DbConnectionDialog(profile=profile).exec() == QDialog.Accepted


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Stationery Store")
    _install_russian_translation(app)

    table_resizer = _AutoResizeTablesFilter(app)
    app.installEventFilter(table_resizer)

    if not _configure_database():
        return 0

    login = LoginWindow()
    if login.exec() != QDialog.Accepted or login.current_user is None:
        return 0

    try:
        window = MainWindow(login.current_user)
    except SQLAlchemyError:
        QMessageBox.critical(
            None,
            "Ошибка подключения",
            "Не удалось подключиться к базе данных PostgreSQL при запуске главного окна.",
        )
        return 1

    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
