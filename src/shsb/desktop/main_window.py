"""Multi-document desktop shell for the SH-SB hybrid Python IDE."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QTabWidget,
    QToolBar,
)

from shsb.core.graph import GraphStore
from shsb.desktop.canvas import CanvasScene, CanvasView, NodePalette
from shsb.desktop.code_editor import CodeEditor
from shsb.desktop.document_session import HybridDocumentSession
from shsb.desktop.node_inspector import NodeInspector
from shsb.desktop.project_explorer import ProjectExplorer
from shsb.desktop.theme import ThemeManager


class WorkspaceArea(QTabWidget):
    """Multi-document workspace with independent Code and Blueprint tabs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("workspace_tabs")
        self.setTabsClosable(True)
        self.setMovable(True)
        self.tabCloseRequested.connect(self.close_tab)
        self.on_tab_close_requested = None
        self.new_workspace()

    def new_workspace(self):
        view = CanvasView(parent=self)
        index = self.addTab(view, "Untitled Blueprint")
        self.setCurrentIndex(index)
        return view

    def current_canvas(self):
        widget = self.currentWidget()
        return widget if isinstance(widget, CanvasView) else None

    def close_tab(self, index):
        if self.count() <= 1:
            return
        widget = self.widget(index)
        if self.on_tab_close_requested is not None:
            self.on_tab_close_requested(widget)
            return
        self.removeTab(index)
        widget.deleteLater()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SH-SB — Hybrid Python IDE")
        self.resize(1600, 1000)
        self.project_root: Path | None = None
        self.sessions: dict[str, HybridDocumentSession] = {}
        self.editors: dict[str, CodeEditor] = {}
        self.graph_views: dict[str, CanvasView] = {}
        self._sync_timers: dict[str, QTimer] = {}
        self._inspector_scene = None

        self.workspace = WorkspaceArea(self)
        self.workspace.on_tab_close_requested = self._close_workspace_tab
        self.setCentralWidget(self.workspace)

        self.project_explorer = ProjectExplorer()
        self.project_explorer.on_file_open = self.open_source_file
        self.project_dock = self._dock(
            "Project Explorer", self.project_explorer, Qt.DockWidgetArea.LeftDockWidgetArea
        )
        self.sidebar_dock = self.project_dock

        self.node_palette = NodePalette()
        self.palette_dock = self._dock(
            "Node Library", self.node_palette, Qt.DockWidgetArea.LeftDockWidgetArea
        )
        self.node_palette_dock = self.palette_dock
        self.splitDockWidget(self.project_dock, self.palette_dock, Qt.Orientation.Vertical)

        self.properties = NodeInspector()
        self.properties.on_name_changed = self._handle_node_rename
        self.properties_dock = self._dock(
            "Inspector", self.properties, Qt.DockWidgetArea.RightDockWidgetArea
        )

        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setObjectName("output_console")
        self.console.appendPlainText("SH-SB Hybrid IDE ready.")
        self.console_dock = self._dock(
            "Output", self.console, Qt.DockWidgetArea.BottomDockWidgetArea
        )
        self.workspace.currentChanged.connect(self._sync_inspector)
        self._sync_inspector()
        self._menus()
        self._toolbar()
        self.statusBar().showMessage("Ready • Open a project or a Python file")
        self.theme = "dark"

    def _dock(self, title, widget, area):
        dock = QDockWidget(title, self)
        dock.setObjectName("dock_" + title.lower().replace(" ", "_"))
        dock.setWidget(widget)
        dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable
            | QDockWidget.DockWidgetFeature.DockWidgetFloatable
        )
        self.addDockWidget(area, dock)
        return dock

    def _action(self, menu, text, shortcut, callback):
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(shortcut)
        action.triggered.connect(callback)
        menu.addAction(action)
        return action

    def _menus(self):
        file_menu = self.menuBar().addMenu("File")
        self._action(file_menu, "Open Project…", "Ctrl+Shift+O", self.open_project)
        self._action(file_menu, "Open File…", "Ctrl+O", self.open_file_dialog)
        self._action(file_menu, "Open Graph…", "Ctrl+Shift+G", self.open_graph_dialog)
        self._action(file_menu, "Save", "Ctrl+S", self.save_current_file)
        self._action(file_menu, "New Blueprint", "Ctrl+N", self.workspace.new_workspace)
        file_menu.addSeparator()
        self._action(file_menu, "Exit", "Alt+F4", self.close)

        graph_menu = self.menuBar().addMenu("Blueprint")
        self._action(graph_menu, "Add Node", "Ctrl+Shift+N", self.add_node)
        self._action(graph_menu, "Group Selected", "Ctrl+G", self.group_selected)
        self._action(graph_menu, "Delete Selected", "Delete", self.delete_selected)
        self._action(graph_menu, "Undo", "Ctrl+Z", self.undo)
        self._action(graph_menu, "Redo", "Ctrl+Y", self.redo)
        self._action(
            graph_menu, "Apply Blueprint to Code", "Ctrl+Shift+S", self.apply_blueprint_to_code
        )
        self._action(graph_menu, "Frame All Nodes", "Home", self.frame_all)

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
        self._action(language_menu, "English", "", lambda: self.set_language("en"))
        self._action(language_menu, "فارسی", "", lambda: self.set_language("fa"))
        panels = view_menu.addMenu("Panels")
        for dock in (self.project_dock, self.palette_dock, self.properties_dock, self.console_dock):
            self._action(
                panels,
                dock.windowTitle(),
                "",
                lambda checked=False, target=dock: target.setVisible(not target.isVisible()),
            )

    def _toolbar(self):
        bar = QToolBar("Main Toolbar", self)
        bar.setObjectName("main_toolbar")
        bar.setMovable(False)
        self.addToolBar(bar)
        for label, callback in (
            ("Open Project", self.open_project),
            ("Open File", self.open_file_dialog),
            ("Save", self.save_current_file),
            ("New Blueprint", self.workspace.new_workspace),
            ("Add Node", self.add_node),
            ("Apply Blueprint", self.apply_blueprint_to_code),
        ):
            action = QAction(label, self)
            action.triggered.connect(callback)
            bar.addAction(action)

    def open_project(self):
        directory = QFileDialog.getExistingDirectory(
            self, "Open Project", str(self.project_root or Path.home())
        )
        if not directory:
            return
        try:
            self.project_root = Path(directory).resolve()
            self.project_explorer.set_project(self.project_root)
            self._refresh_editor_completions()
            self.setWindowTitle("SH-SB — " + self.project_root.name)
            self.console.appendPlainText("Opened project: " + str(self.project_root))
            self.statusBar().showMessage("Project opened", 2500)
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Project open failed", str(error))

    def open_graph_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Blueprint Graph",
            str(self.project_root or Path.home()),
            "SH-SB Graph (*.json)",
        )
        if not path:
            return
        try:
            graph = GraphStore.load(Path(path))
            view = CanvasView(CanvasScene(graph), self.workspace)
            index = self.workspace.addTab(view, Path(path).name + " • Blueprint")
            self.workspace.setCurrentIndex(index)
            self.console.appendPlainText("Opened graph: " + path)
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Graph open failed", str(error))

    def _refresh_editor_completions(self):
        symbols = self.project_explorer.symbol_names()
        for editor in self.editors.values():
            editor.set_completions(symbols)

    def open_file_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Source File",
            str(self.project_root or Path.home()),
            "Python and project files (*.py *.md *.toml *.json *.txt)",
        )
        if path:
            self.open_source_file(Path(path))

    def open_source_file(self, path: Path):
        path = path.resolve()
        if path.suffix != ".py":
            try:
                editor = CodeEditor(path, self.workspace)
                index = self.workspace.addTab(editor, path.name + " • Code")
                self.workspace.setCurrentIndex(index)
                return
            except (OSError, UnicodeError) as error:
                QMessageBox.critical(self, "File open failed", str(error))
                return

        root = self.project_root or path.parent
        if self.project_root is None:
            self.project_root = root.resolve()
            try:
                self.project_explorer.set_project(self.project_root)
            except OSError as error:
                self.console.appendPlainText("Project Explorer warning: " + str(error))
        if not path.is_relative_to(root):
            QMessageBox.warning(
                self, "Outside Project", "Open a project that contains this Python file first."
            )
            return
        key = str(path)
        if key in self.sessions:
            editor = self.editors[key]
            graph_view = self.graph_views[key]
            self.workspace.setCurrentWidget(editor)
            return

        try:
            session = HybridDocumentSession(root, path)
            editor = CodeEditor(path, self.workspace)
            editor.set_completions(self.project_explorer.symbol_names())
            graph_view = CanvasView(
                CanvasScene(session.graph, command_stack=session.commands),
                self.workspace,
                session=session,
            )
            graph_view.document_session = session
            self.sessions[key] = session
            self.editors[key] = editor
            self.graph_views[key] = graph_view

            code_index = self.workspace.addTab(editor, path.name + " • Code")
            self.workspace.addTab(graph_view, path.name + " • Blueprint")
            self.workspace.setCurrentIndex(code_index)

            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.setInterval(300)
            timer.timeout.connect(
                lambda current=session, code=editor, view=graph_view: self._sync_code_to_graph(
                    current, code, view
                )
            )
            editor.editor.textChanged.connect(timer.start)
            self._sync_timers[key] = timer
            graph_view.canvas_scene.graphChanged.connect(
                lambda current=session: self._persist_session_graph(current)
            )
            graph_view.applyBlueprintRequested.connect(self.apply_blueprint_to_code)
            self.console.appendPlainText("Opened shared Code/Blueprint document: " + str(path))
            self._sync_inspector()
        except (OSError, UnicodeError, ValueError) as error:
            QMessageBox.critical(self, "Python document failed", str(error))

    def _close_workspace_tab(self, widget):
        """Close paired views together and never silently discard modified source."""
        key = next(
            (
                path
                for path, editor in self.editors.items()
                if widget is editor or widget is self.graph_views.get(path)
            ),
            None,
        )
        if key is None:
            if isinstance(widget, CodeEditor) and widget.is_modified:
                choice = QMessageBox.question(
                    self,
                    "Unsaved changes",
                    f"Save changes to {widget.path.name} before closing?",
                    QMessageBox.StandardButton.Save
                    | QMessageBox.StandardButton.Discard
                    | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Save,
                )
                if choice == QMessageBox.StandardButton.Cancel:
                    return
                if choice == QMessageBox.StandardButton.Save and not self._save_editor(widget):
                    return
            index = self.workspace.indexOf(widget)
            if index >= 0 and self.workspace.count() > 1:
                self.workspace.removeTab(index)
                widget.deleteLater()
            return

        editor = self.editors[key]
        timer = self._sync_timers.get(key)
        if timer is not None:
            timer.stop()
        discarded = False
        if editor.is_modified:
            choice = QMessageBox.question(
                self,
                "Unsaved changes",
                f"Save changes to {editor.path.name} before closing its Code and Blueprint tabs?",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save,
            )
            if choice == QMessageBox.StandardButton.Cancel:
                if timer is not None:
                    timer.start()
                return
            if choice == QMessageBox.StandardButton.Save and not self._save_editor(editor):
                if timer is not None:
                    timer.start()
                return
            discarded = choice == QMessageBox.StandardButton.Discard
            if discarded:
                try:
                    editor.load()
                except (OSError, UnicodeError) as error:
                    QMessageBox.critical(self, "Reload failed", str(error))
                    if timer is not None:
                        timer.start()
                    return
                self._sync_code_to_graph(self.sessions[key], editor, self.graph_views[key])
        if not discarded and not editor.is_modified:
            session = self.sessions[key]
            self._sync_code_to_graph(session, editor, self.graph_views[key])

        timer = self._sync_timers.pop(key, None)
        if timer is not None:
            timer.stop()
            timer.deleteLater()
        for tab in (editor, self.graph_views[key]):
            index = self.workspace.indexOf(tab)
            if index >= 0:
                self.workspace.removeTab(index)
            tab.deleteLater()

        self.editors.pop(key, None)
        self.graph_views.pop(key, None)
        self.sessions.pop(key, None)
        self.statusBar().showMessage("Closed document: " + editor.path.name, 2500)

    def _persist_session_graph(self, session):
        """Persist one shared Blueprint sidecar and report failures to the user."""
        try:
            session.save_graph()
        except (OSError, ValueError) as error:
            message = f"Could not save Blueprint sidecar for {session.source_path}: {error}"
            self.statusBar().showMessage(message, 7000)
            self.console.appendPlainText(message)
            return False
        return True

    def _sync_code_to_graph(self, session, editor, graph_view):
        source = editor.editor.toPlainText()
        if session.refresh_from_source(source):
            graph_view.canvas_scene.rebuild()
            self._persist_session_graph(session)
            if session.last_sync_warnings:
                self.statusBar().showMessage(
                    "Blueprint refreshed with warnings: " + "; ".join(session.last_sync_warnings),
                    7000,
                )
            else:
                self.statusBar().showMessage("Code and Blueprint structure synchronized", 1800)
            return True
        self.statusBar().showMessage(session.last_parse_error or "Python syntax error", 4000)
        return False

    def _save_editor(self, editor):
        """Save source first, then refresh its graph sidecar from the saved text."""
        key = str(editor.path.resolve())
        timer = self._sync_timers.get(key)
        if timer is not None:
            timer.stop()
        try:
            editor.save()
        except OSError as error:
            QMessageBox.critical(self, "Save failed", str(error))
            return False

        session = self.sessions.get(key)
        if session is not None:
            synchronized = self._sync_code_to_graph(session, editor, self.graph_views[key])
            if not synchronized:
                self.statusBar().showMessage(
                    "Source saved; Blueprint retains the last valid parsed structure.",
                    5000,
                )
        if session is not None:
            self._refresh_other_document_sessions(session)
        self.console.appendPlainText("Saved: " + str(editor.path))
        if session is None or synchronized:
            self.statusBar().showMessage("File saved", 2000)
        return True

    def _refresh_other_document_sessions(self, changed_session):
        """Refresh references in other open documents after a source file is saved."""
        for key, session in tuple(self.sessions.items()):
            if session is changed_session:
                continue
            editor = self.editors.get(key)
            graph_view = self.graph_views.get(key)
            if editor is None or graph_view is None:
                continue
            if not session.refresh_from_source(editor.editor.toPlainText()):
                continue
            graph_view.canvas_scene.rebuild()
            self._persist_session_graph(session)
            if session.last_sync_warnings:
                self.console.appendPlainText(
                    "Reference update warnings for "
                    + str(session.source_path)
                    + ": "
                    + "; ".join(session.last_sync_warnings)
                )

    def apply_blueprint_to_code(self):
        view = self.workspace.current_canvas()
        if view is None or view.document_session is None:
            self.statusBar().showMessage("Open a Python document's Blueprint tab first.", 3000)
            return
        session = view.document_session
        key = str(session.source_path)
        editor = self.editors.get(key)
        if editor is None:
            return
        try:
            updated = session.apply_blueprint_to_source(editor.editor.toPlainText())
            editor.editor.setPlainText(updated)
            self.workspace.setCurrentWidget(editor)
            self.statusBar().showMessage(
                "Blueprint changes staged in the editor. Press Ctrl+S to save the source file.",
                5000,
            )
        except (ValueError, KeyError) as error:
            QMessageBox.warning(self, "Blueprint sync blocked", str(error))

    def save_current_file(self):
        widget = self.workspace.currentWidget()
        if isinstance(widget, CodeEditor):
            self._save_editor(widget)
            return
        view = self.workspace.current_canvas()
        if view is None:
            return
        if view.document_session is not None:
            try:
                view.document_session.save_graph()
                self.statusBar().showMessage("Blueprint sidecar saved", 2000)
            except (OSError, ValueError) as error:
                QMessageBox.critical(self, "Blueprint save failed", str(error))
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Graph", "", "SH-SB Graph (*.json)")
        if path:
            try:
                GraphStore.save(view.canvas_scene.graph, Path(path))
                self.console.appendPlainText("Saved graph: " + path)
            except (OSError, ValueError) as error:
                QMessageBox.critical(self, "Graph save failed", str(error))

    def _disconnect_inspector_scene(self):
        """Disconnect the inspector from the exact scene it previously observed."""
        previous_scene = self._inspector_scene
        self._inspector_scene = None
        if previous_scene is None:
            return
        try:
            previous_scene.selectionChanged.disconnect(self._inspect_selection)
        except (RuntimeError, TypeError):
            # The view may already have scheduled its Qt scene for deletion.
            pass

    def _sync_inspector(self, index=None):
        view = self.workspace.current_canvas()
        if view is None:
            self._disconnect_inspector_scene()
            self.properties.inspect(None)
            return

        scene = view.canvas_scene
        if scene is not self._inspector_scene:
            self._disconnect_inspector_scene()
            self._inspector_scene = scene
            scene.selectionChanged.connect(self._inspect_selection)
        self._inspect_selection()

    def _inspect_selection(self):
        view = self.workspace.current_canvas()
        if view is None:
            return
        selected = [item for item in view.canvas_scene.selectedItems() if hasattr(item, "node_id")]
        node = (
            view.canvas_scene.graph.nodes.get(selected[0].node_id) if len(selected) == 1 else None
        )
        self.properties.inspect(node)

    def _handle_node_rename(self, node, requested_name):
        view = self.workspace.current_canvas()
        if view is None or node.id not in view.canvas_scene.graph.nodes:
            view = next(
                (
                    self.workspace.widget(index)
                    for index in range(self.workspace.count())
                    if isinstance(self.workspace.widget(index), CanvasView)
                    and node.id in self.workspace.widget(index).canvas_scene.graph.nodes
                ),
                None,
            )
        if view is None:
            self.properties.inspect(None)
            return
        try:
            view.canvas_scene.rename_node(node.id, requested_name)
        except ValueError as error:
            QMessageBox.warning(self, "Invalid node name", str(error))
            self.properties.inspect(node)
            return
        selected_item = view.canvas_scene.node_items.get(node.id)
        if selected_item is not None:
            selected_item.setSelected(True)
        self.properties.inspect(view.canvas_scene.graph.nodes[node.id])

    def add_node(self):
        view = self.workspace.current_canvas()
        if view is None:
            view = self.workspace.new_workspace()
        node = view.canvas_scene.add_node(view.mapToScene(view.viewport().rect().center()))
        self.console.appendPlainText("Added node " + node.id[:8])

    def group_selected(self):
        view = self.workspace.current_canvas()
        if view and not view.canvas_scene.group_selected():
            self.statusBar().showMessage("Select at least two nodes.", 2500)

    def delete_selected(self):
        view = self.workspace.current_canvas()
        if view:
            count = view.canvas_scene.delete_selected()
            self.statusBar().showMessage("Deleted " + str(count) + " node(s)", 2000)

    def undo(self):
        view = self.workspace.current_canvas()
        if view:
            view.canvas_scene.undo()

    def redo(self):
        view = self.workspace.current_canvas()
        if view:
            view.canvas_scene.redo()

    def frame_all(self):
        view = self.workspace.current_canvas()
        if view:
            view.focus_all()

    def set_theme(self, name):
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        if app is not None:
            ThemeManager.apply(app, name)
            self.theme = name

    def set_language(self, language):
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

    def closeEvent(self, event):
        """Prompt for every modified source document before closing the application."""
        editors = [
            self.workspace.widget(index)
            for index in range(self.workspace.count())
            if isinstance(self.workspace.widget(index), CodeEditor)
            and self.workspace.widget(index).is_modified
        ]
        for editor in editors:
            key = str(editor.path.resolve())
            timer = self._sync_timers.get(key)
            if timer is not None:
                timer.stop()
            choice = QMessageBox.question(
                self,
                "Unsaved changes",
                f"Save changes to {editor.path.name} before exiting SH-SB?",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save,
            )
            if choice == QMessageBox.StandardButton.Cancel:
                if timer is not None:
                    timer.start()
                event.ignore()
                return
            if choice == QMessageBox.StandardButton.Discard:
                try:
                    editor.load()
                except (OSError, UnicodeError) as error:
                    QMessageBox.critical(self, "Reload failed", str(error))
                    event.ignore()
                    return
                self._sync_code_to_graph(self.sessions[key], editor, self.graph_views[key])
            if choice == QMessageBox.StandardButton.Save and not self._save_editor(editor):
                if timer is not None:
                    timer.start()
                event.ignore()
                return

        for key, session in self.sessions.items():
            editor = self.editors.get(key)
            if editor is not None and not editor.is_modified:
                self._sync_code_to_graph(session, editor, self.graph_views[key])
            try:
                session.save_graph()
            except (OSError, ValueError) as error:
                QMessageBox.critical(self, "Blueprint save failed", str(error))
                event.ignore()
                return
        self._disconnect_inspector_scene()
        event.accept()
