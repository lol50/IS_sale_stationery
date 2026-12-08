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
from app.services.supplier_service import SupplierService
from app.ui.dialogs.supplier_dialog import SupplierDialog


class SuppliersWidget(QWidget):
    def __init__(self, actor: CurrentUser, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._actor = actor
        self._service = SupplierService()
        self._suppliers: list = []

        self._table = QTableWidget(0, 5)
        self._table.setHorizontalHeaderLabels(
            ["ID", "Название", "Контактное лицо", "Телефон", "Email"]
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
            self._suppliers = list(self._service.list_suppliers())
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Поставщики", describe_error(exc))
            return
        self._table.setRowCount(len(self._suppliers))
        for row, supplier in enumerate(self._suppliers):
            self._table.setItem(row, 0, QTableWidgetItem(str(supplier.id)))
            self._table.setItem(row, 1, QTableWidgetItem(supplier.name))
            self._table.setItem(row, 2, QTableWidgetItem(supplier.contact_person))
            self._table.setItem(row, 3, QTableWidgetItem(supplier.phone))
            self._table.setItem(row, 4, QTableWidgetItem(supplier.email))

    def _selected(self):
        row = self._table.currentRow()
        if row < 0:
            return None
        supplier_id = int(self._table.item(row, 0).text())
        return next(s for s in self._suppliers if s.id == supplier_id)

    def _on_add(self) -> None:
        dialog = SupplierDialog(self)
        if dialog.exec():
            try:
                self._service.create(
                    self._actor,
                    dialog.name,
                    dialog.contact_person,
                    dialog.phone,
                    dialog.email,
                    dialog.address,
                )
                self.refresh()
            except (AppError, SQLAlchemyError) as exc:
                QMessageBox.warning(self, "Поставщик", describe_error(exc))

    def _on_edit(self) -> None:
        supplier = self._selected()
        if supplier is None:
            QMessageBox.information(self, "Поставщик", "Выберите поставщика в таблице.")
            return
        dialog = SupplierDialog(self, supplier=supplier)
        if dialog.exec():
            try:
                self._service.update(
                    self._actor,
                    supplier.id,
                    dialog.name,
                    dialog.contact_person,
                    dialog.phone,
                    dialog.email,
                    dialog.address,
                )
                self.refresh()
            except (AppError, SQLAlchemyError) as exc:
                QMessageBox.warning(self, "Поставщик", describe_error(exc))

    def _on_delete(self) -> None:
        supplier = self._selected()
        if supplier is None:
            QMessageBox.information(self, "Поставщик", "Выберите поставщика в таблице.")
            return
        confirm = QMessageBox.question(
            self, "Удаление поставщика", "Удалить выбранного поставщика?"
        )
        if confirm != QMessageBox.Yes:
            return
        try:
            self._service.delete(self._actor, supplier.id)
            self.refresh()
        except (AppError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Поставщик", describe_error(exc))