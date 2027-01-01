"""Project tree with safe AST indexing, drag payloads and basic file management."""

from __future__ import annotations

import ast
import json
import shutil
from pathlib import Path

from PySide6.QtCore import QMimeData, Qt
from PySide6.QtGui import QDrag
from PySide6.QtWidgets import QInputDialog, QMenu, QMessageBox, QTreeWidget, QTreeWidgetItem

PROJECT_ITEM_MIME = "application/x-shsb-project-symbol+json"
VISIBLE_SUFFIXES = {".py", ".md", ".toml", ".json", ".txt", ".yaml", ".yml", ".ini", ".cfg", ".csv"}
IGNORED_DIRECTORIES = {
    "__pycache__",
    ".venv",
    "venv",
    "node_modules",
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "dist",
    "build",
}


class ProjectExplorer(QTreeWidget):
    """Project tree with AST symbols and guarded create/rename/delete operations."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("project_explorer")
        self.setHeaderHidden(True)
        self.setDragEnabled(True)
        self.setAnimated(True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
        self.on_file_open = None
        self.can_mutate_path = None
        self.root_path: Path | None = None
        self.itemDoubleClicked.connect(self._open_item)

    def set_project(self, root: Path):
        root = root.expanduser().resolve()
        if not root.is_dir():
            raise NotADirectoryError(root)
        self.root_path = root
        self.clear()
        item = QTreeWidgetItem([root.name])
        item.setData(0, Qt.ItemDataRole.UserRole, {"kind": "directory", "path": str(root)})
        self.addTopLevelItem(item)
        self._populate(item, root)
        item.setExpanded(True)

    def refresh(self):
        if self.root_path is not None:
            self.set_project(self.root_path)

    def _populate(self, parent, directory):
        try:
            children = sorted(directory.iterdir(), key=lambda p: (p.is_file(), p.name.casefold()))
        except OSError:
            return
        for path in children:
            # Never follow symlinks/junctions while traversing an opened project.
            if path.is_symlink() or path.is_junction():
                continue
            if path.name.startswith(".") or path.name in IGNORED_DIRECTORIES:
                continue
            if path.is_dir():
                item = QTreeWidgetItem([path.name])
                item.setData(0, Qt.ItemDataRole.UserRole, {"kind": "directory", "path": str(path)})
                parent.addChild(item)
                self._populate(item, path)
            elif path.is_file() and path.suffix.lower() in VISIBLE_SUFFIXES:
                kind = "python_file" if path.suffix.lower() == ".py" else "file"
                item = QTreeWidgetItem([path.name])
                item.setData(0, Qt.ItemDataRole.UserRole, {"kind": kind, "path": str(path)})
                parent.addChild(item)
                if path.suffix.lower() == ".py":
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

    def _selected_path(self) -> Path | None:
        item = self.currentItem()
        if item is None:
            return self.root_path
        payload = item.data(0, Qt.ItemDataRole.UserRole) or {}
        raw_path = payload.get("path")
        if not isinstance(raw_path, str):
            return None
        return Path(raw_path).resolve()

    def _target_directory(self) -> Path:
        if self.root_path is None:
            raise RuntimeError("Open a project before creating files.")
        selected = self._selected_path()
        if selected is None:
            return self.root_path
        return selected if selected.is_dir() else selected.parent

    def _validate_child_name(self, name: str) -> str:
        normalized = name.strip()
        if (
            not normalized
            or normalized in {".", ".."}
            or Path(normalized).name != normalized
            or "/" in normalized
            or "\\" in normalized
        ):
            raise ValueError("Enter a simple file or folder name without path separators.")
        return normalized

    def create_file(self, name: str) -> Path:
        base = self._target_directory()
        filename = self._validate_child_name(name)
        target = (base / filename).resolve()
        if self.root_path is None or not target.is_relative_to(self.root_path):
            raise ValueError("The new file must remain inside the opened project.")
        if target.exists():
            raise FileExistsError(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.touch(exist_ok=False)
        self.refresh()
        return target

    def create_folder(self, name: str) -> Path:
        base = self._target_directory()
        folder = self._validate_child_name(name)
        target = (base / folder).resolve()
        if self.root_path is None or not target.is_relative_to(self.root_path):
            raise ValueError("The new folder must remain inside the opened project.")
        target.mkdir(parents=False, exist_ok=False)
        self.refresh()
        return target

    def _ensure_path_mutable(self, path: Path) -> None:
        if self.can_mutate_path is not None and not self.can_mutate_path(path):
            raise ValueError(
                "Close documents that use this path before renaming or deleting it."
            )

    def rename_selected(self, new_name: str) -> Path:
        source = self._selected_path()
        if source is None or self.root_path is None or source == self.root_path:
            raise ValueError("Select a project file or subfolder to rename.")
        if not source.is_relative_to(self.root_path):
            raise ValueError("The selected path is outside the opened project.")
        self._ensure_path_mutable(source)
        target = source.with_name(self._validate_child_name(new_name))
        if target.exists():
            raise FileExistsError(target)
        source.rename(target)
        self.refresh()
        return target

    def delete_selected(self) -> Path:
        target = self._selected_path()
        if target is None or self.root_path is None or target == self.root_path:
            raise ValueError("The project root cannot be deleted from the Project Explorer.")
        if not target.is_relative_to(self.root_path):
            raise ValueError("The selected path is outside the opened project.")
        self._ensure_path_mutable(target)
        if target.is_symlink() or target.is_junction():
            raise ValueError("Links and junctions cannot be deleted from the Project Explorer.")
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        self.refresh()
        return target

    def _show_context_menu(self, position):
        item = self.itemAt(position)
        if item is not None:
            self.setCurrentItem(item)
        menu = QMenu(self)
        create_file_action = menu.addAction("New File…")
        create_folder_action = menu.addAction("New Folder…")
        menu.addSeparator()
        rename_action = menu.addAction("Rename…")
        delete_action = menu.addAction("Delete…")
        menu.addSeparator()
        refresh_action = menu.addAction("Refresh")

        is_root = item is not None and self.topLevelItem(0) is item
        rename_action.setEnabled(item is not None and not is_root)
        delete_action.setEnabled(item is not None and not is_root)
        selected = self._selected_path()
        create_file_action.setEnabled(self.root_path is not None and selected is not None)
        create_folder_action.setEnabled(self.root_path is not None and selected is not None)

        chosen = menu.exec(self.viewport().mapToGlobal(position))
        if chosen is create_file_action:
            name, accepted = QInputDialog.getText(self, "New File", "File name:")
            if accepted and name.strip():
                try:
                    self.create_file(name)
                except (OSError, ValueError) as error:
                    QMessageBox.warning(self, "Create file failed", str(error))
        elif chosen is create_folder_action:
            name, accepted = QInputDialog.getText(self, "New Folder", "Folder name:")
            if accepted and name.strip():
                try:
                    self.create_folder(name)
                except (OSError, ValueError) as error:
                    QMessageBox.warning(self, "Create folder failed", str(error))
        elif chosen is rename_action:
            old = item.text(0) if item is not None else ""
            name, accepted = QInputDialog.getText(self, "Rename", "New name:", text=old)
            if accepted and name.strip():
                try:
                    self.rename_selected(name)
                except (OSError, ValueError) as error:
                    QMessageBox.warning(self, "Rename failed", str(error))
        elif chosen is delete_action:
            target = self._selected_path()
            if target is not None:
                answer = QMessageBox.question(
                    self,
                    "Delete project item",
                    f"Delete '{target.name}'? This cannot be undone.",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if answer == QMessageBox.StandardButton.Yes:
                    try:
                        self.delete_selected()
                    except (OSError, ValueError) as error:
                        QMessageBox.warning(self, "Delete failed", str(error))
        elif chosen is refresh_action:
            self.refresh()
