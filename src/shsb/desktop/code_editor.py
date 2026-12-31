"""Source editor widget used by the hybrid workspace."""
from pathlib import Path
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QPlainTextEdit,QVBoxLayout,QWidget

class CodeEditor(QWidget):
    def __init__(self,path:Path,parent=None):
        super().__init__(parent)
        self.path=path
        self.editor=QPlainTextEdit(self)
        self.editor.setObjectName("source_editor")
        self.editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.editor.setFont(QFont("Cascadia Code",10))
        self.editor.setPlaceholderText("# Python source")
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.addWidget(self.editor)
        self._saved_text=""
        self.load()

    @property
    def is_modified(self):
        return self.editor.toPlainText()!=self._saved_text

    def load(self):
        self._saved_text=self.path.read_text(encoding="utf-8")
        self.editor.setPlainText(self._saved_text)
        self.editor.document().setModified(False)

    def save(self):
        self.path.write_text(self.editor.toPlainText(),encoding="utf-8")
        self._saved_text=self.editor.toPlainText()
        self.editor.document().setModified(False)
