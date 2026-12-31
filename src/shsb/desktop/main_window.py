"""SH-SB desktop shell."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QLabel,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QTabWidget,
    QWidget,
)

from shsb.core.graph import GraphStore
from shsb.desktop.canvas import CanvasScene, CanvasView, NodePalette
from shsb.desktop.theme import ThemeManager


class WorkspaceArea(QTabWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setTabsClosable(True)
        self.setMovable(True)
        self.tabCloseRequested.connect(self.close_tab)
        self.new_workspace()

    def new_workspace(self) -> CanvasView:
        view = CanvasView(parent=self)
        self.addTab(view, f"Workspace {self.count() + 1}")
        self.setCurrentWidget(view)
        return view

    def current_canvas(self) -> CanvasView:
        return self.currentWidget()

    def close_tab(self, index: int) -> None:
        if self.count() > 1:
            widget = self.widget(index)
            self.removeTab(index)
            widget.deleteLater()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SH-SB")
        self.resize(1400, 900)
        self.workspace = WorkspaceArea(self)
        self.setCentralWidget(self.workspace)

        self.sidebar = QListWidget()
        self.sidebar.addItems(["Workspaces", "Canvas", "Graph"])
        self.sidebar_dock = self._dock(
            "Project", self.sidebar, Qt.DockWidgetArea.LeftDockWidgetArea
        )

        self.node_palette = NodePalette()
        self.node_palette_dock = self._dock(
            "Node Palette", self.node_palette, Qt.DockWidgetArea.LeftDockWidgetArea
        )
        self.splitDockWidget(
            self.sidebar_dock, self.node_palette_dock, Qt.Orientation.Vertical
        )

        self.properties = QLabel("Select a node to inspect its properties.")
        self.properties_dock = self._dock(
            "Properties", self.properties, Qt.DockWidgetArea.RightDockWidgetArea
        )
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.appendPlainText("SH-SB ready.")
        self.console_dock = self._dock(
            "Console", self.console, Qt.DockWidgetArea.BottomDockWidgetArea
        )
        self.statusBar().showMessage("Ready")
        self.theme = "dark"
        self._menus()

    def _dock(self, title: str, widget: QWidget, area: Qt.DockWidgetArea) -> QDockWidget:
        dock = QDockWidget(title, self)
        dock.setObjectName(f"dock_{title.lower().replace(' ', '_')}")
        dock.setWidget(widget)
        dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable
            | QDockWidget.DockWidgetFeature.DockWidgetFloatable
        )
        self.addDockWidget(area, dock)
        return dock

    def _menus(self) -> None:
        file_menu = self.menuBar().addMenu("File")
        self._action(file_menu, "New Workspace", "Ctrl+N", self.workspace.new_workspace)
        self._action(file_menu, "Open Graph…", "Ctrl+O", self.open_graph)
        self._action(file_menu, "Save Graph…", "Ctrl+S", self.save_graph)
        file_menu.addSeparator()
        self._action(file_menu, "Exit", "Alt+F4", self.close)

        graph_menu = self.menuBar().addMenu("Graph")
        self._action(graph_menu, "Add Node", "Ctrl+Shift+N", self.add_node)
        self._action(graph_menu, "Group Selected", "Ctrl+G", self.group_selected)
        self._action(
            graph_menu,
            "Undo",
            "Ctrl+Z",
            lambda checked=False: self.workspace.current_canvas().canvas_scene.undo(),
        )
        self._action(
            graph_menu,
            "Redo",
            "Ctrl+Y",
            lambda checked=False: self.workspace.current_canvas().canvas_scene.redo(),
        )

        view_menu = self.menuBar().addMenu("View")
        theme_menu = view_menu.addMenu("Theme")
        for name in ("dark", "light"):
            self._action(
                theme_menu,
                name.title(),
                "",
                lambda checked=False, selected=name: self.set_theme(selected),
            )
        language_menu = view_menu.addMenu("Language")
        self._action(
            language_menu, "English", "", lambda checked=False: self.set_language("en")
        )
        self._action(
            language_menu, "فارسی", "", lambda checked=False: self.set_language("fa")
        )

    def _action(self, menu, text: str, shortcut: str, callback) -> None:
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(shortcut)
        action.triggered.connect(callback)
        menu.addAction(action)

    def add_node(self) -> None:
        view = self.workspace.current_canvas()
        node = view.canvas_scene.add_node(view.mapToScene(view.viewport().rect().center()))
        self.console.appendPlainText(f"Added node {node.id[:8]}")

    def group_selected(self) -> None:
        if not self.workspace.current_canvas().canvas_scene.group_selected():
            self.statusBar().showMessage("Select at least two nodes.", 2500)

    def save_graph(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Graph", "", "SH-SB Graph (*.json)"
        )
        if path:
            try:
                GraphStore.save(self.workspace.current_canvas().canvas_scene.graph, Path(path))
                self.console.appendPlainText(f"Saved {path}")
            except (OSError, ValueError) as error:
                QMessageBox.critical(self, "Save failed", str(error))

    def open_graph(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Graph", "", "SH-SB Graph (*.json)"
        )
        if path:
            try:
                graph = GraphStore.load(Path(path))
                view = CanvasView(CanvasScene(graph), self.workspace)
                self.workspace.addTab(view, Path(path).stem)
                self.workspace.setCurrentWidget(view)
            except (OSError, ValueError) as error:
                QMessageBox.critical(self, "Open failed", str(error))

    def set_theme(self, name: str) -> None:
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        if app is not None:
            ThemeManager.apply(app, name)
            self.theme = name

    def set_language(self, language: str) -> None:
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        if app is not None:
            app.setLayoutDirection(
                Qt.LayoutDirection.RightToLeft
                if language == "fa"
                else Qt.LayoutDirection.LeftToRight
            )
        self.statusBar().showMessage(
            "زبان فارسی فعال شد." if language == "fa" else "English enabled.", 2500
        )
