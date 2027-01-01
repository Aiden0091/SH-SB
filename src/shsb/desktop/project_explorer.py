"""Project tree with safe AST indexing and drag payloads."""

from __future__ import annotations

import ast
import json
from pathlib import Path

from PySide6.QtCore import QMimeData, Qt
from PySide6.QtGui import QDrag
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem

PROJECT_ITEM_MIME = "application/x-shsb-project-symbol+json"


class ProjectExplorer(QTreeWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("project_explorer")
        self.setHeaderHidden(True)
        self.setDragEnabled(True)
        self.setAnimated(True)
        self.on_file_open = None
        self.root_path = None
        self.itemDoubleClicked.connect(self._open_item)

    def set_project(self, root: Path):
        root = root.resolve()
        if not root.is_dir():
            raise NotADirectoryError(root)
        self.root_path = root
        self.clear()
        item = QTreeWidgetItem([root.name])
        item.setData(0, Qt.ItemDataRole.UserRole, {"kind": "directory", "path": str(root)})
        self.addTopLevelItem(item)
        self._populate(item, root)
        item.setExpanded(True)

    def _populate(self, parent, directory):
        try:
            children = sorted(directory.iterdir(), key=lambda p: (p.is_file(), p.name.casefold()))
        except OSError:
            return
        for path in children:
            # Do not follow symlinks: they can escape the project root or create
            # recursive directory cycles when indexing an untrusted workspace.
            if path.is_symlink() or path.is_junction():
                continue
            if path.name.startswith(".") or path.name in {
                "__pycache__",
                ".venv",
                "venv",
                "node_modules",
            }:
                continue
            if path.is_dir():
                item = QTreeWidgetItem([path.name])
                item.setData(0, Qt.ItemDataRole.UserRole, {"kind": "directory", "path": str(path)})
                parent.addChild(item)
                self._populate(item, path)
            elif path.is_file() and path.suffix in {".py", ".md", ".toml", ".json", ".txt"}:
                kind = "python_file" if path.suffix == ".py" else "file"
                item = QTreeWidgetItem([path.name])
                item.setData(0, Qt.ItemDataRole.UserRole, {"kind": kind, "path": str(path)})
                parent.addChild(item)
                if path.suffix == ".py":
                    self._add_symbols(item, path)

    def _add_symbols(self, parent, path):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except (OSError, UnicodeError, SyntaxError):
            return
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                args = [
                    a.arg for a in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)
                ]
                item = QTreeWidgetItem(["ƒ  " + node.name + "(" + ", ".join(args) + ")"])
                item.setData(
                    0,
                    Qt.ItemDataRole.UserRole,
                    {"kind": "function", "path": str(path), "name": node.name, "args": args},
                )
                parent.addChild(item)
            elif isinstance(node, ast.ClassDef):
                child = QTreeWidgetItem(["class " + node.name])
                child.setData(
                    0,
                    Qt.ItemDataRole.UserRole,
                    {"kind": "class", "path": str(path), "name": node.name},
                )
                parent.addChild(child)
                for member in node.body:
                    if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        args = [
                            a.arg
                            for a in (
                                *member.args.posonlyargs,
                                *member.args.args,
                                *member.args.kwonlyargs,
                            )
                        ]
                        method = QTreeWidgetItem(
                            ["ƒ  " + member.name + "(" + ", ".join(args) + ")"]
                        )
                        method.setData(
                            0,
                            Qt.ItemDataRole.UserRole,
                            {
                                "kind": "method",
                                "path": str(path),
                                "name": node.name + "." + member.name,
                                "args": args,
                            },
                        )
                        child.addChild(method)

    def _open_item(self, item, column):
        data = item.data(0, Qt.ItemDataRole.UserRole) or {}
        if data.get("kind") in {"python_file", "file"} and self.on_file_open:
            self.on_file_open(Path(data["path"]))

    def symbol_names(self):
        names = set()
        stack = [self.topLevelItem(index) for index in range(self.topLevelItemCount())]
        while stack:
            item = stack.pop()
            data = item.data(0, Qt.ItemDataRole.UserRole) or {}
            if data.get("kind") in {"function", "class"}:
                name = data.get("name")
                if isinstance(name, str) and name.isidentifier():
                    names.add(name)
            stack.extend(item.child(index) for index in range(item.childCount()))
        return sorted(names)

    @staticmethod
    def mime_data_for_item(item):
        data = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        if not isinstance(data, dict) or data.get("kind") not in {
            "python_file",
            "file",
            "function",
            "class",
        }:
            return None
        mime = QMimeData()
        mime.setData(PROJECT_ITEM_MIME, json.dumps(data).encode("utf-8"))
        return mime

    def startDrag(self, supported_actions):
        mime = self.mime_data_for_item(self.currentItem())
        if mime is None:
            return
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(Qt.DropAction.CopyAction)
