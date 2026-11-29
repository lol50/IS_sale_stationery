from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QComboBox, QCompleter


class _FocusSelectAllFilter(QObject):
    """При клике в поле выделяет текст или открывает подсказки, чтобы сразу печатать."""

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.MouseButtonRelease and obj.hasFocus():
            obj.selectAll()
        return super().eventFilter(obj, event)


def make_searchable(combo: QComboBox, placeholder: str = "Поиск...") -> None:
    """Настраивает QComboBox: пустое поле с подсказкой + живой поиск по любой части текста."""
    combo.setEditable(True)
    combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
    combo.setCurrentIndex(-1)

    line_edit = combo.lineEdit()
    if line_edit is not None:
        line_edit.setPlaceholderText(placeholder)
        line_edit.setClearButtonEnabled(True)  # крестик справа для мгновенной очистки
        filt = _FocusSelectAllFilter(line_edit)
        line_edit.installEventFilter(filt)

    completer = QCompleter(combo.model(), combo)
    completer.setFilterMode(Qt.MatchFlag.MatchContains)
    completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
    combo.setCompleter(completer)
