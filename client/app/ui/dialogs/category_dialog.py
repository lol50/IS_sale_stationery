from __future__ import annotations

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QWidget

from app.models.category import Category


class CategoryDialog(QDialog):
    """Create/edit dialog for a single category. Returns the entered name via `.name`."""

    def __init__(self, parent: QWidget | None = None, category: Category | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Категория" if category is None else "Изменить категорию")
        self.setMinimumWidth(320)

        self._name_edit = QLineEdit(category.name if category else "")

        form = QFormLayout()
        form.addRow("Название:", self._name_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        # Настройка кнопки ОК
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

        form.addRow(buttons)
        self.setLayout(form)

    @property
    def name(self) -> str:
        return self._name_edit.text().strip()
