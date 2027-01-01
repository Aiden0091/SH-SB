"""Standalone UI-stack evaluation shell; not part of the SH-SB product app."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_PREFERRED_BINDING", "PySide6")

from NodeGraphQt import BaseNode, NodeGraph, NodesPaletteWidget, PropertiesBinWidget
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import (
    QApplication,
    QDockWidget,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from shsb.desktop.code_editor import CodeEditor
from shsb.desktop.project_explorer import ProjectExplorer


class SHSBPrototypeNode(BaseNode):
    """Prototype node showing execution-flow and data ports."""

    __identifier__ = "io.shsb.prototype"
    NODE_NAME = "Function Node"

    def __init__(self):
        super().__init__()
        self.add_input("Exec In", color=(225, 231, 239), multi_input=True)
        self.add_input("Value", color=(72, 185, 232), multi_input=True)
        self.add_output("Exec Out", color=(225, 231, 239), multi_output=True)
        self.add_output("Result", color=(85, 198, 164), multi_output=True)
        self.add_text_input(
            "expression",
            label="Value",
            text="42",
            placeholder_text="Python expression",
            tooltip="Prototype input value; no code is executed.",
        )


class WelcomePage(QWidget):
    """Start page for testing the product navigation model."""

    def __init__(self, on_open_project, on_open_file, on_new_blueprint, parent=None):
        super().__init__(parent)
        self.setObjectName("welcome_page")
        title = QLabel("SH-SB")
        title.setObjectName("welcome_title")
        subtitle = QLabel("Hybrid Python IDE  ·  Code meets Blueprint")
        subtitle.setObjectName("welcome_subtitle")

        actions = QVBoxLayout()
        actions.setSpacing(9)
        for label, callback in (
            ("Open Project", on_open_project),
            ("Open File", on_open_file),
            ("New Blueprint", on_new_blueprint),
        ):
            button = QPushButton(label)
            button.setMinimumHeight(42)
            button.clicked.connect(callback)
            actions.addWidget(button)
        action_panel = QWidget()
        action_panel.setObjectName("welcome_actions")
        action_panel.setLayout(actions)
        action_panel.setFixedWidth(250)

        recent = QVBoxLayout()
        recent_title = QLabel("Recent")
        recent_title.setObjectName("welcome_section")
        recent_empty = QLabel("No recent projects yet.\nOpen a folder to begin.")
        recent_empty.setObjectName("welcome_muted")
        recent.addWidget(recent_title)
        recent.addSpacing(8)
        recent.addWidget(recent_empty)
        recent.addStretch(1)
        recent_widget = QWidget()
        recent_widget.setLayout(recent)

        columns = QHBoxLayout()
        columns.setSpacing(42)
        columns.addWidget(action_panel, 0, Qt.AlignmentFlag.AlignTop)
        columns.addWidget(recent_widget, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 44, 48, 44)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(28)
        layout.addLayout(columns)
        layout.addStretch(1)


class PrototypeMainWindow(QMainWindow):
    """Evaluation shell using NodeGraphQt as a disposable graph view."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("SH-SB — UI Stack Evaluation")
        self.resize(1500, 950)
        self.project_root: Path | None = None
        self._editors: dict[str, CodeEditor] = {}
        self._graph = None
        self._graph_widget = None

        self.tabs = QTabWidget(self)
        self.tabs.setObjectName("prototype_workspace")
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self._close_tab)
        self.setCentralWidget(self.tabs)

        self.explorer = ProjectExplorer()
        self.explorer.on_file_open = self.open_file
        self.project_dock = self._dock(
            "Project Explorer", self.explorer, Qt.DockWidgetArea.LeftDockWidgetArea
        )
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setObjectName("prototype_output")
        self.output.setFont(QFont("Cascadia Code", 9))
        self.output.appendPlainText("UI Stack Evaluation ready.")
        self.output_dock = self._dock("Output", self.output, Qt.DockWidgetArea.BottomDockWidgetArea)

        self.welcome = WelcomePage(
            self.open_project_dialog, self.open_file_dialog, self.create_blueprint
        )
        self.tabs.addTab(self.welcome, "Welcome")
        self._create_actions()
        self._create_toolbar()
        self._apply_style()
        self.statusBar().showMessage(
            "Evaluation only · External candidates are not product dependencies"
        )

    def _dock(self, title: str, widget: QWidget, area: Qt.DockWidgetArea) -> QDockWidget:
        dock = QDockWidget(title, self)
        dock.setObjectName("evaluation_" + title.lower().replace(" ", "_"))
        dock.setWidget(widget)
        dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable
            | QDockWidget.DockWidgetFeature.DockWidgetFloatable
            | QDockWidget.DockWidgetFeature.DockWidgetClosable
        )
        self.addDockWidget(area, dock)
        return dock

    def _create_actions(self):
        file_menu = self.menuBar().addMenu("File")
        for label, shortcut, callback in (
            ("Open Project…", "Ctrl+Shift+O", self.open_project_dialog),
            ("Open File…", "Ctrl+O", self.open_file_dialog),
            ("New Blueprint", "Ctrl+N", self.create_blueprint),
            ("Save", "Ctrl+S", self.save_current),
            ("Exit", "Alt+F4", self.close),
        ):
            action = QAction(label, self)
            action.setShortcut(shortcut)
            action.triggered.connect(callback)
            file_menu.addAction(action)

        view_menu = self.menuBar().addMenu("View")
        panels_menu = view_menu.addMenu("Panels")
        for dock in (self.project_dock, self.output_dock):
            action = QAction(dock.windowTitle(), self)
            action.setCheckable(True)
            action.setChecked(True)
            action.triggered.connect(dock.setVisible)
            dock.visibilityChanged.connect(action.setChecked)
            panels_menu.addAction(action)

    def _create_toolbar(self):
        toolbar = QToolBar("Workspace", self)
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        for label, callback in (
            ("Open Project", self.open_project_dialog),
            ("Open File", self.open_file_dialog),
            ("New Blueprint", self.create_blueprint),
            ("Save", self.save_current),
        ):
            action = QAction(label, self)
            action.triggered.connect(callback)
            toolbar.addAction(action)

    def _apply_style(self):
        self.setStyleSheet(
            """
            QMainWindow, QWidget { background: #171c25; color: #dce5f0; }
            QMenuBar { background: #202936; padding: 5px; }
            QMenuBar::item { padding: 6px 12px; }
            QMenu { background: #202936; border: 1px solid #3b4a5d; }
            QMenu::item:selected { background: #34485f; }
            QToolBar { background: #202936; border: 0; border-bottom: 1px solid #344154; spacing: 6px; padding: 7px; }
            QToolButton, QPushButton { background: #2b3b50; border: 1px solid #435771; border-radius: 5px; padding: 8px 13px; color: #e5edf6; }
            QToolButton:hover, QPushButton:hover { background: #36516e; }
            QDockWidget { border: 1px solid #313e50; }
            QDockWidget::title { background: #222d3b; padding: 8px 10px; color: #b9c8d9; font-weight: 600; }
            QTabWidget::pane { border: 1px solid #303d4f; }
            QTabBar::tab { background: #222c39; padding: 9px 16px; border-right: 1px solid #354356; }
            QTabBar::tab:selected { background: #2d4054; border-top: 2px solid #57b9dc; }
            QTreeWidget, QPlainTextEdit { background: #191f29; border: 0; selection-background-color: #385878; }
            QTreeWidget::item { padding: 5px; }
            QTreeWidget::item:hover { background: #29394c; }
            #welcome_title { font-size: 30pt; font-weight: 650; color: #f0f5fb; }
            #welcome_subtitle { font-size: 12pt; color: #9dafc3; }
            #welcome_section { font-size: 14pt; font-weight: 600; }
            #welcome_muted { color: #8b9db2; }
            #welcome_actions { background: #202b39; border: 1px solid #34455a; border-radius: 9px; padding: 14px; }
            """
        )

    def open_project_dialog(self):
        directory = QFileDialog.getExistingDirectory(
            self, "Open Project", str(self.project_root or Path.home())
        )
        if not directory:
            return
        try:
            self.project_root = Path(directory).resolve()
            self.explorer.set_project(self.project_root)
            self.setWindowTitle("SH-SB — " + self.project_root.name + " [Evaluation]")
            self.output.appendPlainText("Opened project: " + str(self.project_root))
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Open Project failed", str(error))

    def open_file_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open File", str(self.project_root or Path.home()), "Python files (*.py)"
        )
        if path:
            self.open_file(Path(path))

    def open_file(self, path: Path):
        path = path.resolve()
        key = str(path)
        if key in self._editors:
            self.tabs.setCurrentWidget(self._editors[key])
            return
        try:
            editor = CodeEditor(path, self.tabs)
        except (OSError, UnicodeError) as error:
            QMessageBox.critical(self, "Open File failed", str(error))
            return
        self._editors[key] = editor
        index = self.tabs.addTab(editor, path.name + " · Code")
        self.tabs.setCurrentIndex(index)
        self.output.appendPlainText("Opened code: " + str(path))

    def create_blueprint(self):
        if self._graph_widget is not None:
            self.tabs.setCurrentWidget(self._graph_widget)
            return self._graph_widget

        graph = NodeGraph()
        graph.register_node(SHSBPrototypeNode)
        graph.set_pipe_style(1)
        widget = graph.widget
        widget.setObjectName("nodegraphqt_prototype")
        widget.setMinimumSize(800, 560)

        palette = NodesPaletteWidget(parent=self, node_graph=graph)
        properties = PropertiesBinWidget(parent=self, node_graph=graph)
        palette_dock = self._dock(
            "Node Palette (NodeGraphQt)", palette, Qt.DockWidgetArea.LeftDockWidgetArea
        )
        properties_dock = self._dock(
            "Node Properties (NodeGraphQt)", properties, Qt.DockWidgetArea.RightDockWidgetArea
        )
        self.splitDockWidget(self.project_dock, palette_dock, Qt.Orientation.Vertical)
        self.output.appendPlainText(
            "NodeGraphQt prototype loaded. Graph model is isolated from shsb.core.graph."
        )

        source = graph.create_node(
            "io.shsb.prototype.SHSBPrototypeNode",
            name="Input / Source",
            pos=(40, 160),
            color="#244d68",
        )
        operation = graph.create_node(
            "io.shsb.prototype.SHSBPrototypeNode",
            name="Python Function",
            pos=(400, 160),
            color="#354b72",
        )
        output = graph.create_node(
            "io.shsb.prototype.SHSBPrototypeNode",
            name="Output",
            pos=(760, 160),
            color="#225347",
        )
        source.output(0).connect_to(operation.input(0))
        source.output(1).connect_to(operation.input(1))
        operation.output(0).connect_to(output.input(0))
        operation.output(1).connect_to(output.input(1))

        self._graph = graph
        self._graph_widget = widget
        self._graph_palette = palette_dock
        self._graph_properties = properties_dock
        index = self.tabs.addTab(widget, "Untitled · Blueprint Prototype")
        self.tabs.setCurrentIndex(index)
        return widget

    def save_current(self):
        widget = self.tabs.currentWidget()
        if widget in self._editors.values():
            try:
                widget.save()
                self.output.appendPlainText("Saved source: " + str(widget.path))
            except OSError as error:
                QMessageBox.critical(self, "Save failed", str(error))
            return
        if widget is self._graph_widget and self._graph is not None:
            path, _ = QFileDialog.getSaveFileName(
                self, "Save NodeGraphQt session", "", "NodeGraphQt Session (*.json)"
            )
            if path:
                try:
                    self._graph.save_session(path)
                    self.output.appendPlainText("Saved candidate session: " + path)
                except (OSError, ValueError) as error:
                    QMessageBox.critical(self, "Save Blueprint failed", str(error))

    def _close_tab(self, index):
        widget = self.tabs.widget(index)
        if widget is self.welcome:
            return
        if widget in self._editors.values() and widget.is_modified:
            choice = QMessageBox.question(
                self,
                "Unsaved changes",
                f"Save {widget.path.name} before closing?",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save,
            )
            if choice == QMessageBox.StandardButton.Cancel:
                return
            if choice == QMessageBox.StandardButton.Save:
                widget.save()
        self.tabs.removeTab(index)
        widget.deleteLater()
        for key, editor in tuple(self._editors.items()):
            if editor is widget:
                self._editors.pop(key, None)

    def closeEvent(self, event):
        for editor in tuple(self._editors.values()):
            if not editor.is_modified:
                continue
            choice = QMessageBox.question(
                self,
                "Unsaved changes",
                f"Save {editor.path.name} before exiting?",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save,
            )
            if choice == QMessageBox.StandardButton.Cancel:
                event.ignore()
                return
            if choice == QMessageBox.StandardButton.Save:
                try:
                    editor.save()
                except OSError as error:
                    QMessageBox.critical(self, "Save failed", str(error))
                    event.ignore()
                    return
        event.accept()


def main() -> int:
    app = QApplication.instance() or QApplication([])
    app.setApplicationName("SH-SB UI Stack Evaluation")
    window = PrototypeMainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
