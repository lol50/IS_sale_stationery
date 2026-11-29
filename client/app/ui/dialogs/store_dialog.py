from __future__ import annotations

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QWidget

from app.models.store import Store


class StoreDialog(QDialog):
    def __init__(self, parent: QWidget | None = None, store: Store | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Магазин" if store is None else "Изменить магазин")
        self.setMinimumWidth(360)

        self._name_edit = QLineEdit(store.name if store else "")
        self._address_edit = QLineEdit(store.address if store else "")

        form = QFormLayout()
        form.addRow("Название:", self._name_edit)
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
    def address(self) -> str:
        return self._address_edit.text().strip()
