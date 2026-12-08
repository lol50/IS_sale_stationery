from __future__ import annotations

from contextlib import nullcontext

from PySide6.QtCore import QEvent, QObject, QSignalBlocker, Qt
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


def selected_option_index(combo: QComboBox) -> int:
    index = combo.currentIndex()
    if index >= 0 and combo.itemText(index) == combo.currentText():
        return index
    return combo.findText(combo.currentText())


def replace_options(combo: QComboBox, options: list[tuple[str, int | None]]) -> None:
    """Refresh the labels while keeping the selected record if it still exists."""
    previous_text = combo.currentText()
    previous_index = selected_option_index(combo)
    selected_id = combo.itemData(previous_index)
    line_edit = combo.lineEdit()
    editor_blocker = QSignalBlocker(line_edit) if line_edit is not None else nullcontext()
    with QSignalBlocker(combo), editor_blocker:
        combo.clear()
        for label, record_id in options:
            combo.addItem(label, userData=record_id)
        index = combo.findData(selected_id) if previous_index >= 0 else -1
        combo.setCurrentIndex(index if combo.isEditable() else max(0, index))
        if combo.isEditable() and previous_index < 0:
            combo.setEditText(previous_text)
