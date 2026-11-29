from __future__ import annotations

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QWidget

from app.models.supplier import Supplier


class SupplierDialog(QDialog):
    def __init__(self, parent: QWidget | None = None, supplier: Supplier | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Поставщик" if supplier is None else "Изменить поставщика")
        self.setMinimumWidth(380)

        self._name_edit = QLineEdit(supplier.name if supplier else "")
        self._contact_edit = QLineEdit(supplier.contact_person if supplier else "")
        self._phone_edit = QLineEdit(supplier.phone if supplier else "")
        self._email_edit = QLineEdit(supplier.email if supplier else "")
        self._address_edit = QLineEdit(supplier.address if supplier else "")

        form = QFormLayout()
        form.addRow("Название:", self._name_edit)
        form.addRow("Контактное лицо:", self._contact_edit)
        form.addRow("Телефон:", self._phone_edit)
        form.addRow("Email:", self._email_edit)
        form.addRow("Адрес:", self._address_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

        ok_btn = buttons.button(QDialogButtonBox.Ok)
        if ok_btn:
            ok_btn.setText("ОК")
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

    @property
    def name(self) -> str:
        return self._name_edit.text().strip()

    @property
    def contact_person(self) -> str:
        return self._contact_edit.text().strip()

    @property
    def phone(self) -> str:
        return self._phone_edit.text().strip()

    @property
    def email(self) -> str:
        return self._email_edit.text().strip()

    @property
    def address(self) -> str:
        return self._address_edit.text().strip()
