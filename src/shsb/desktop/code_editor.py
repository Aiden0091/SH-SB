"""Python source editor with syntax highlighting, line numbers and completion."""

from __future__ import annotations

import builtins
import hashlib
import keyword
import os
import re
import tempfile
from pathlib import Path

from PySide6.QtCore import QRect, QSize, QStringListModel, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QKeyEvent,
    QPainter,
    QSyntaxHighlighter,
    QTextCharFormat,
    QTextEdit,
    QTextFormat,
)
from PySide6.QtWidgets import QCompleter, QPlainTextEdit, QVBoxLayout, QWidget


class PythonHighlighter(QSyntaxHighlighter):
    """Dependency-free syntax highlighting for the Python source editor."""

    def __init__(self, document):
        super().__init__(document)

        def style(color, bold=False, italic=False):
            result = QTextCharFormat()
            result.setForeground(QColor(color))
            if bold:
                result.setFontWeight(QFont.Weight.Bold)
            if italic:
                result.setFontItalic(True)
            return result

        self.rules = []
        for word in keyword.kwlist:
            self.rules.append((re.compile(r"\b" + re.escape(word) + r"\b"), style("#c792ea", True)))
        for word in dir(builtins):
            if not word.startswith("_"):
                self.rules.append((re.compile(r"\b" + re.escape(word) + r"\b"), style("#82aaff")))
        self.rules.extend(
            [
                (re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\''), style("#c3e88d")),
                (re.compile(r"\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b"), style("#f78c6c")),
                (re.compile(r"(?<=def )\w+|(?<=class )\w+"), style("#82aaff", True)),
                (re.compile(r"^\s*@\w+"), style("#ffcb6b")),
                (re.compile(r"#.*$"), style("#728198", italic=True)),
            ]
        )

    def highlightBlock(self, text):
        for pattern, formatting in self.rules:
            for match in pattern.finditer(text):
                self.setFormat(match.start(), match.end() - match.start(), formatting)


class LineNumberArea(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self):
        return QSize(self.editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self.editor.line_number_area_paint_event(event)


class PythonTextEdit(QPlainTextEdit):
    """QPlainTextEdit with line-number gutter and a keyboard-driven completer."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.cursorPositionChanged.connect(self.highlight_current_line)
        self.update_line_number_area_width(0)
        self.highlighter = PythonHighlighter(self.document())
        candidates = sorted(
            set(keyword.kwlist) | {name for name in dir(builtins) if not name.startswith("_")}
        )
        self.completer = QCompleter(self)
        self.completer.setModel(QStringListModel(candidates, self.completer))
        self.completer.setWidget(self)
        self.completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.activated.connect(self.insert_completion)
        self._completion_prefix = ""

    def line_number_area_width(self):
        digits = len(str(max(1, self.blockCount())))
        return 14 + self.fontMetrics().horizontalAdvance("9") * digits

    def update_line_number_area_width(self, _):
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def update_line_number_area(self, rect, dy):
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        rect = self.contentsRect()
        self.line_number_area.setGeometry(
            QRect(rect.left(), rect.top(), self.line_number_area_width(), rect.height())
        )

    def line_number_area_paint_event(self, event):
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor("#151a22"))
        block = self.firstVisibleBlock()
        number = block.blockNumber()
        top = int(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + int(self.blockBoundingRect(block).height())
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                color = "#62c4e8" if block == self.textCursor().block() else "#728198"
                painter.setPen(QColor(color))
                painter.drawText(
                    0,
                    top,
                    self.line_number_area.width() - 7,
                    self.fontMetrics().height(),
                    Qt.AlignmentFlag.AlignRight,
                    str(number + 1),
                )
            block = block.next()
            top = bottom
            if block.isValid():
                bottom = top + int(self.blockBoundingRect(block).height())
            number += 1

    def highlight_current_line(self):
        selections = []
        if not self.isReadOnly():
            selection = QTextEdit.ExtraSelection()
            selection.format.setBackground(QColor("#263242"))
            selection.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
            selection.cursor = self.textCursor()
            selection.cursor.clearSelection()
            selections.append(selection)
        self.setExtraSelections(selections)

    def insert_completion(self, completion):
        cursor = self.textCursor()
        cursor.select(cursor.SelectionType.WordUnderCursor)
        cursor.insertText(completion)
        self.setTextCursor(cursor)

    def show_completions(self):
        cursor = self.textCursor()
        cursor.select(cursor.SelectionType.WordUnderCursor)
        prefix = cursor.selectedText()
        if len(prefix) < 2:
            self.completer.popup().hide()
            return
        self._completion_prefix = prefix
        self.completer.setCompletionPrefix(prefix)
        rect = self.cursorRect()
        rect.setWidth(self.completer.popup().sizeHintForColumn(0) + 24)
        self.completer.complete(rect)

    def keyPressEvent(self, event: QKeyEvent):
        if self.completer.popup().isVisible() and event.key() in (
            Qt.Key.Key_Enter,
            Qt.Key.Key_Return,
            Qt.Key.Key_Escape,
            Qt.Key.Key_Tab,
            Qt.Key.Key_Backtab,
        ):
            event.ignore()
            return
        if (
            event.key() == Qt.Key.Key_Space
            and event.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            self.show_completions()
            return
        super().keyPressEvent(event)
        if event.text() and (event.text().isalnum() or event.text() == "_"):
            self.show_completions()
        elif not event.text() or not (event.text().isalnum() or event.text() == "_"):
            self.completer.popup().hide()


class FileSaveConflictError(OSError):
    """Raised when a source file changed on disk after it was opened."""


class CodeEditor(QWidget):
    """Editable source file surface; its textChanged signal drives the shared session."""

    def __init__(self, path: Path, parent=None):
        super().__init__(parent)
        self.path = Path(path)
        self.editor = PythonTextEdit(self)
        self.editor.setObjectName("source_editor")
        self.editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.editor.setFont(QFont("Cascadia Code", 10))
        self.editor.setTabStopDistance(4 * self.editor.fontMetrics().horizontalAdvance(" "))
        self.editor.setPlaceholderText("# Start writing Python…")
        self._saved_text = ""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.editor)
        self.load()

    def set_completions(self, symbols):
        candidates = set(keyword.kwlist) | {
            name for name in dir(builtins) if not name.startswith("_")
        }
        candidates.update(
            symbol for symbol in symbols if isinstance(symbol, str) and symbol.isidentifier()
        )
        self.editor.completer.setModel(QStringListModel(sorted(candidates), self.editor.completer))

    @property
    def is_modified(self):
        return self.editor.toPlainText() != self._saved_text

    def load(self):
        raw_text = self.path.read_bytes().decode("utf-8")
        self._newline = "\r\n" if "\r\n" in raw_text else "\n"
        self._saved_text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
        self._saved_hash = hashlib.sha256(self._saved_text.encode("utf-8")).hexdigest()
        self.editor.setPlainText(self._saved_text)
        self.editor.document().setModified(False)

    def save(self):
        """Atomically save without silently overwriting an external edit."""
        current_text = self.editor.toPlainText()
        try:
            raw_disk_text = self.path.read_bytes().decode("utf-8")
            disk_text = raw_disk_text.replace("\r\n", "\n").replace("\r", "\n")
        except (OSError, UnicodeError) as error:
            raise FileSaveConflictError(
                f"Cannot verify the current file before saving: {self.path}"
            ) from error
        disk_hash = hashlib.sha256(disk_text.encode("utf-8")).hexdigest()
        if disk_hash != self._saved_hash:
            raise FileSaveConflictError(
                f"{self.path} changed on disk after it was opened. "
                "Reload or compare the external changes before saving."
            )

        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="",
                dir=self.path.parent,
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                temporary.write(current_text.replace("\n", self._newline))
                temporary.flush()
                os.fsync(temporary.fileno())
            os.replace(temporary_path, self.path)
        except OSError:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
            raise

        self._saved_text = current_text
        self._saved_hash = hashlib.sha256(current_text.encode("utf-8")).hexdigest()
        self.editor.document().setModified(False)
