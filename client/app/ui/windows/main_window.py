from __future__ import annotations

from PySide6.QtWidgets import QLabel, QMainWindow, QMessageBox, QStatusBar, QTabWidget

from app.services.auth_service import CurrentUser
from app.ui.widgets.categories_widget import CategoriesWidget
from app.ui.widgets.products_widget import ProductsWidget
from app.ui.widgets.purchases_widget import PurchasesWidget
from app.ui.widgets.sales_widget import SalesWidget
from app.ui.widgets.stocks_widget import StocksWidget
from app.ui.widgets.stores_widget import StoresWidget
from app.ui.widgets.suppliers_widget import SuppliersWidget
from app.ui.widgets.users_widget import UsersWidget

_ROLE_LABELS = {"ADMIN": "Администратор", "EMPLOYEE": "Сотрудник"}

_CONTENT_BG = "#D8E8D7"
_BAR_COLOR  = "#BBDBAC"
_ACCENT     = "#006B00"
_TAB_BG     = "#ECECEC"
_HEADER_BG  = "#E6E6E6"


class MainWindow(QMainWindow):
    """Main application window: a tab per section, tab set depends on the role."""

    def __init__(self, current_user: CurrentUser) -> None:
        super().__init__()
        self._current_user = current_user
        self.setWindowTitle("ИС сети магазинов канцтоваров")
        self.resize(1000, 640)

        tabs = QTabWidget()
        tabs.addTab(ProductsWidget(current_user), "Товары")
        if current_user.is_admin:
            tabs.addTab(CategoriesWidget(current_user), "Категории")
            tabs.addTab(StoresWidget(current_user), "Магазины")
            tabs.addTab(SuppliersWidget(current_user), "Поставщики")
            tabs.addTab(UsersWidget(current_user), "Сотрудники")
        tabs.addTab(StocksWidget(current_user), "Остатки")
        if current_user.is_admin:
            tabs.addTab(PurchasesWidget(current_user), "Поставки")
        tabs.addTab(SalesWidget(current_user), "Продажи")

        # Глобальные стили для всего окна
        self.setStyleSheet(f"""
            /* ===== Стили для вкладок ===== */
            QTabWidget::pane {{
                background-color: {_CONTENT_BG};
                border: 1px solid #B8CCB6;
            }}
            QTabWidget > QWidget {{
                background-color: {_CONTENT_BG};
            }}

            /* Невыбранные вкладки */
            QTabBar::tab {{
                background-color: {_TAB_BG};
                color: #000000;
                padding: 6px 14px;
                border: 1px solid #C0C0C0;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }}
            QTabBar::tab:hover {{
                background-color: #E0E0E0;
            }}

            /* Выбранная вкладка */
            QTabBar::tab:selected {{
                color: {_ACCENT};
                font-weight: bold;
                background-color: {_TAB_BG};
                border: 2px solid {_ACCENT};
                border-bottom: none;
                padding: 5px 13px;
            }}

            /* ===== СТИЛИ ДЛЯ ТАБЛИЦ ===== */
            /* Меняем ТОЛЬКО верхние заголовки (названия столбцов) */
            QHeaderView::section:horizontal {{
                background-color: {_HEADER_BG};
                font-weight: bold;
                color: #000000;
                padding: 4px;
                border: 1px solid #C0C0C0;
            }}
        """)

        for i in range(tabs.count()):
            w = tabs.widget(i)
            if w is not None:
                w.setObjectName("TabContent")
                w.setAutoFillBackground(True)

        self.setCentralWidget(tabs)

        # Стили для статус-бара (нижней плашки)
        status_bar = QStatusBar()
        status_bar.setStyleSheet(f"""
            QStatusBar {{
                background-color: {_BAR_COLOR};
                color: #000000;
                border-top: 1px solid #A8C99A;
            }}
            QStatusBar QLabel {{
                color: #000000;
                padding: 0 6px;
            }}
        """)
        status_bar.addPermanentWidget(
            QLabel(
                f"Пользователь: {current_user.full_name} "
                f"({_ROLE_LABELS.get(current_user.role.value, current_user.role.value)})"
            )
        )
        self.setStatusBar(status_bar)
        tabs.currentChanged.connect(self._refresh_tab)
        self._refresh_tab(tabs.currentIndex())

    def _refresh_tab(self, index: int) -> None:
        tab = self.centralWidget().widget(index)
        if tab is not None:
            tab.refresh()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        confirm = QMessageBox.question(self, "Выход", "Завершить работу приложения?")
        if confirm == QMessageBox.Yes:
            event.accept()
        else:
            event.ignore()