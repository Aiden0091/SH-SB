"""Multi-document desktop shell for the SH-SB hybrid Python IDE."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QInputDialog,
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
from shsb.desktop.graph_export import graph_from_python_snapshot, graph_to_python_snapshot
from shsb.desktop.node_inspector import NodeInspector
from shsb.desktop.project_explorer import ProjectExplorer
from shsb.desktop.theme import ThemeManager
from shsb.desktop.welcome import WelcomePage


class WorkspaceArea(QTabWidget):
    """Multi-document workspace with independent Code and Blueprint tabs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("workspace_tabs")
        self.setTabsClosable(True)
        self.setMovable(True)
        self.tabCloseRequested.connect(self.close_tab)
        self.on_tab_close_requested = None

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
        if widget.objectName() == "welcome_page":
            return
        if self.on_tab_close_requested is not None:
            self.on_tab_close_requested(widget)
            return
        self.removeTab(index)
        widget.deleteLater()


class MainWindow(QMainWindow):
    WINDOW_LAYOUT_VERSION = 2

    def __init__(self, settings: QSettings | None = None):
        super().__init__()
        self.setWindowTitle("SH-SB — Hybrid Python IDE")
        self.resize(1600, 1000)
        self.project_root: Path | None = None
        self.sessions: dict[str, HybridDocumentSession] = {}
        self.editors: dict[str, CodeEditor] = {}
        self.graph_views: dict[str, CanvasView] = {}
        self._sync_timers: dict[str, QTimer] = {}
        self._inspector_scene = None
        self._graph_previews: dict[int, QPlainTextEdit] = {}
        self._graph_preview_sources: dict[QPlainTextEdit, CanvasView] = {}
        self._welcome_dock_visibility: dict[QDockWidget, bool] | None = None
        self._welcome_toolbar_visible = True
        self._welcome_status_visible = True
        self.settings = settings or QSettings("SH-SB", "SH-SB")
        self.setDockNestingEnabled(True)

        self.workspace = WorkspaceArea(self)
        self.workspace.on_tab_close_requested = self._close_workspace_tab
        self.setCentralWidget(self.workspace)
        self.welcome_page = WelcomePage(self.workspace)
        self.workspace.addTab(self.welcome_page, "Welcome")
        self.workspace.setCurrentWidget(self.welcome_page)
        self.welcome_page.openProjectRequested.connect(self.open_project)
        self.welcome_page.openRecentProjectRequested.connect(self.open_project_path)
        self.welcome_page.newProjectRequested.connect(self.create_project)
        self.welcome_page.openFileRequested.connect(self.open_file_dialog)
        self.welcome_page.newBlueprintRequested.connect(self.new_blueprint)

        self.project_explorer = ProjectExplorer()
        self.project_explorer.on_file_open = self.open_source_file
        self.project_explorer.can_mutate_path = self._can_mutate_project_path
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
        self.properties.on_open_source = self._open_node_source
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
        self.statusBar().showMessage("Ready • Open a project, a Python file or a Blueprint")
        self.theme = "dark"
        self._restore_window_state()
        self.workspace.currentChanged.connect(self._update_workspace_chrome)
        self._update_workspace_chrome()

    def _dock(self, title, widget, area):
        dock = QDockWidget(title, self)
        dock.setObjectName("dock_" + title.lower().replace(" ", "_"))
        dock.setWidget(widget)
        dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable
            | QDockWidget.DockWidgetFeature.DockWidgetFloatable
            | QDockWidget.DockWidgetFeature.DockWidgetClosable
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
        self._action(file_menu, "Open Blueprint…", "Ctrl+Shift+G", self.open_graph_dialog)
        self._action(file_menu, "Save", "Ctrl+S", self.save_current_file)
        self._action(file_menu, "Save Blueprint As JSON…", "Ctrl+Alt+S", self.save_graph_as_json)
        self._action(file_menu, "Export Python Snapshot…", "Ctrl+Shift+E", self.export_graph_python)
        self._action(file_menu, "New Blueprint", "Ctrl+N", self.new_blueprint)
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

        code_menu = self.menuBar().addMenu("Code")
        self._action(code_menu, "Show Code", "F7", self.show_code_view)
        self._action(code_menu, "Show Blueprint", "F8", self.show_blueprint_view)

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
            panels.addAction(dock.toggleViewAction())
        view_menu.addSeparator()
        self._action(view_menu, "Reset Window Layout", "", self._reset_window_layout)

    def _toolbar(self):
        bar = QToolBar("Main Toolbar", self)
        bar.setObjectName("main_toolbar")
        bar.setMovable(True)
        self.main_toolbar = bar
        self.addToolBar(bar)
        for label, callback in (
            ("Open Project", self.open_project),
            ("Open File", self.open_file_dialog),
            ("Save", self.save_current_file),
            ("New Blueprint", self.new_blueprint),
            ("Add Node", self.add_node),
            ("Code", self.show_code_view),
            ("Blueprint", self.show_blueprint_view),
            ("Apply Blueprint", self.apply_blueprint_to_code),
        ):
            action = QAction(label, self)
            action.triggered.connect(callback)
            bar.addAction(action)

    def open_project(self):
        directory = QFileDialog.getExistingDirectory(
            self, "Open Project", str(self.project_root or Path.home())
        )
        if directory:
            self.open_project_path(directory)

    def open_project_path(self, directory, *, show_workspace: bool = True):
        try:
            root = Path(directory).expanduser().resolve()
            if not root.is_dir():
                raise NotADirectoryError(root)
            self.project_root = root
            self.project_explorer.set_project(root)
            self._refresh_editor_completions()
            self.welcome_page.add_recent_project(root)
            self.setWindowTitle("SH-SB — " + root.name)
            self.console.appendPlainText("Opened project: " + str(root))
            self.statusBar().showMessage("Project opened", 2500)
            if show_workspace and self.workspace.currentWidget() is self.welcome_page:
                # Welcome is a start page, not the destination after a project is opened.
                # Reuse an existing workspace tab or create a project-level Blueprint canvas.
                target = next(
                    (
                        self.workspace.widget(index)
                        for index in reversed(range(self.workspace.count()))
                        if self.workspace.widget(index) is not self.welcome_page
                    ),
                    None,
                )
                if target is None:
                    target = self.workspace.new_workspace()
                    self.workspace.setTabText(
                        self.workspace.indexOf(target), root.name + " • Workspace"
                    )
                self.workspace.setCurrentWidget(target)
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Project open failed", str(error))

    def create_project(self):
        parent = QFileDialog.getExistingDirectory(
            self, "Choose a location for the new project", str(self.project_root or Path.home())
        )
        if not parent:
            return
        name, accepted = QInputDialog.getText(self, "New Project", "Project name:")
        if not accepted or not name.strip():
            return
        normalized = name.strip()
        if (
            normalized in {".", ".."}
            or Path(normalized).name != normalized
            or "/" in normalized
            or "\\" in normalized
        ):
            QMessageBox.warning(
                self, "Invalid project name", "Use a project name without path separators."
            )
            return
        slug = "".join(
            char.lower() if char.isascii() and char.isalnum() else "-" for char in normalized
        ).strip("-")
        if not slug:
            slug = "shsb-project"
        parent_path = Path(parent).resolve()
        root = (parent_path / normalized).resolve()
        if root.parent != parent_path:
            QMessageBox.warning(
                self, "Invalid project name", "Project must stay inside the chosen folder."
            )
            return
        try:
            root.mkdir(parents=False, exist_ok=False)
            (root / "main.py").write_text(
                "def main() -> None:\n    print('Hello from SH-SB')\n\n\n"
                "if __name__ == '__main__':\n    main()\n",
                encoding="utf-8",
                newline="",
            )
            (root / "pyproject.toml").write_text(
                '[project]\nname = "' + slug + '"\nversion = "0.1.0"\n'
                'requires-python = ">=3.12"\ndependencies = []\n',
                encoding="utf-8",
                newline="",
            )
            self.open_project_path(root, show_workspace=False)
            self.open_source_file(root / "main.py")
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Project creation failed", str(error))

    def new_blueprint(self):
        view = self.workspace.new_workspace()
        self.workspace.setCurrentWidget(view)
        return view

    def _restore_window_state(self):
        geometry = self.settings.value("window/geometry")
        layout_version = self.settings.value("window/layout_version", 0, type=int)
        state = self.settings.value("window/state")

        # Older releases could persist Welcome's temporary hidden docks as the editor layout.
        # Discard that one-time legacy state and establish a usable editor default.
        if layout_version < self.WINDOW_LAYOUT_VERSION:
            self.settings.remove("window/state")
            state = None
            self.settings.setValue("window/layout_version", self.WINDOW_LAYOUT_VERSION)

        if geometry:
            self.restoreGeometry(geometry)
        if state:
            self.restoreState(state)
        else:
            for dock in self._workspace_docks():
                dock.show()
            self.main_toolbar.show()
            self.statusBar().show()
            self.resizeDocks(
                [self.project_dock, self.palette_dock, self.properties_dock],
                [270, 250, 300],
                Qt.Orientation.Horizontal,
            )

    def _workspace_docks(self) -> tuple[QDockWidget, ...]:
        return (
            self.project_dock,
            self.palette_dock,
            self.properties_dock,
            self.console_dock,
        )

    def _update_workspace_chrome(self, _index: int = -1) -> None:
        """Give Welcome the full workspace area, then restore editor panel visibility."""
        showing_welcome = self.workspace.currentWidget() is self.welcome_page
        self.workspace.tabBar().setVisible(not showing_welcome)
        if showing_welcome:
            if self._welcome_dock_visibility is None:
                # Persist the editor layout before hiding docks for the Welcome page.
                self.settings.setValue("window/layout_version", self.WINDOW_LAYOUT_VERSION)
                self.settings.setValue("window/state", self.saveState())
                self._welcome_dock_visibility = {
                    dock: not dock.isHidden() for dock in self._workspace_docks()
                }
                self._welcome_toolbar_visible = not self.main_toolbar.isHidden()
                self._welcome_status_visible = not self.statusBar().isHidden()
            for dock in self._workspace_docks():
                dock.hide()
            self.main_toolbar.hide()
            self.statusBar().hide()
            return

        if self._welcome_dock_visibility is not None:
            for dock, was_visible in self._welcome_dock_visibility.items():
                dock.setVisible(was_visible)
            self.main_toolbar.show()
            self.statusBar().show()
            self._welcome_dock_visibility = None

    def _persist_window_state(self):
        self.settings.setValue("window/geometry", self.saveGeometry())
        self.settings.setValue("window/layout_version", self.WINDOW_LAYOUT_VERSION)
        # Do not persist Welcome's temporary hidden-dock presentation as editor layout.
        if self.workspace.currentWidget() is not self.welcome_page:
            self.settings.setValue("window/state", self.saveState())

    def _reset_window_layout(self):
        self.settings.remove("window/geometry")
        self.settings.remove("window/state")
        self.settings.setValue("window/layout_version", self.WINDOW_LAYOUT_VERSION)
        self.resize(1600, 1000)
        for dock, area in (
            (self.project_dock, Qt.DockWidgetArea.LeftDockWidgetArea),
            (self.palette_dock, Qt.DockWidgetArea.LeftDockWidgetArea),
            (self.properties_dock, Qt.DockWidgetArea.RightDockWidgetArea),
            (self.console_dock, Qt.DockWidgetArea.BottomDockWidgetArea),
        ):
            self.addDockWidget(area, dock)
            dock.show()
        self.splitDockWidget(self.project_dock, self.palette_dock, Qt.Orientation.Vertical)
        self.statusBar().showMessage("Window layout reset", 2500)

    def open_graph_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Blueprint Graph",
            str(self.project_root or Path.home()),
            "SH-SB Blueprint or Python Snapshot (*.json *.py)",
        )
        if path:
            self.open_graph_path(path)

    def open_graph_path(self, path):
        try:
            graph_path = Path(path).expanduser().resolve()
            if graph_path.suffix.lower() == ".py":
                graph = graph_from_python_snapshot(graph_path.read_text(encoding="utf-8"))
            else:
                graph = GraphStore.load(graph_path)
            view = CanvasView(CanvasScene(graph), self.workspace)
            index = self.workspace.addTab(view, graph_path.name + " • Blueprint")
            self.workspace.setCurrentIndex(index)
            self.console.appendPlainText("Opened graph: " + str(graph_path))
            return view
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Blueprint open failed", str(error))
            return None

    def _can_mutate_project_path(self, target: Path) -> bool:
        """Prevent renaming/deleting a path that owns an open Code/Blueprint session."""
        candidate = target.resolve()
        for source_text in self.editors:
            source = Path(source_text).resolve()
            if source == candidate or source.is_relative_to(candidate):
                return False
        return True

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
        if path.suffix.lower() == ".py":
            try:
                snapshot_graph = graph_from_python_snapshot(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, ValueError):
                snapshot_graph = None
            if snapshot_graph is not None:
                view = CanvasView(CanvasScene(snapshot_graph), self.workspace)
                index = self.workspace.addTab(view, path.name + " • Blueprint")
                self.workspace.setCurrentIndex(index)
                self.console.appendPlainText("Opened Python Blueprint snapshot: " + str(path))
                return
        if path.suffix == ".json":
            try:
                graph = GraphStore.load(path)
            except (OSError, ValueError):
                graph = None
            if graph is not None:
                self.open_graph_path(path)
                return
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
        if widget in self._graph_preview_sources:
            self.export_graph_python()
            return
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

    def _current_blueprint_view(self):
        view = self.workspace.current_canvas()
        if view is not None:
            return view
        widget = self.workspace.currentWidget()
        if widget in self._graph_preview_sources:
            return self._graph_preview_sources[widget]
        return None

    def save_graph_as_json(self):
        view = self._current_blueprint_view()
        if view is None:
            self.statusBar().showMessage("Select a Blueprint tab first.", 2500)
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Blueprint Backup",
            str(self.project_root or Path.home()),
            "SH-SB Blueprint (*.json)",
        )
        if not path:
            return
        destination = Path(path)
        if destination.suffix.lower() != ".json":
            destination = destination.with_suffix(".json")
        try:
            GraphStore.save(view.canvas_scene.graph, destination)
            self.console.appendPlainText("Saved Blueprint backup: " + str(destination))
            self.statusBar().showMessage("Blueprint JSON backup saved", 2500)
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Blueprint backup failed", str(error))

    def export_graph_python(self):
        view = self._current_blueprint_view()
        if view is None:
            self.statusBar().showMessage("Select a Blueprint tab first.", 2500)
            return
        try:
            source = graph_to_python_snapshot(view.canvas_scene.graph)
        except ValueError as error:
            QMessageBox.warning(self, "Python snapshot export blocked", str(error))
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Python Graph Snapshot",
            str(self.project_root or Path.home()),
            "Python file (*.py)",
        )
        if not path:
            return
        destination = Path(path)
        if destination.suffix.lower() != ".py":
            destination = destination.with_suffix(".py")
        try:
            temporary = destination.with_name("." + destination.name + ".tmp")
            temporary.write_text(source, encoding="utf-8", newline="")
            temporary.replace(destination)
            self.console.appendPlainText("Exported Python graph snapshot: " + str(destination))
            self.statusBar().showMessage(
                "Python snapshot exported (structure only; not executable graph code).", 5000
            )
        except OSError as error:
            QMessageBox.critical(self, "Python export failed", str(error))

    def show_code_view(self):
        widget = self.workspace.currentWidget()
        if isinstance(widget, CodeEditor):
            return
        view = self._current_blueprint_view()
        if view is None:
            self.statusBar().showMessage("Select a Code or Blueprint document first.", 2500)
            return
        if view.document_session is not None:
            key = str(view.document_session.source_path)
            editor = self.editors.get(key)
            if editor is not None:
                self.workspace.setCurrentWidget(editor)
                return
        preview = self._graph_previews.get(id(view))
        if preview is None:
            preview = QPlainTextEdit(self.workspace)
            preview.setObjectName("graph_python_snapshot")
            preview.setReadOnly(True)
            preview.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
            preview.setPlainText(graph_to_python_snapshot(view.canvas_scene.graph))
            self._graph_previews[id(view)] = preview
            self._graph_preview_sources[preview] = view
            self.workspace.addTab(preview, "Python Snapshot")
        else:
            preview.setPlainText(graph_to_python_snapshot(view.canvas_scene.graph))
        self.workspace.setCurrentWidget(preview)
        self.statusBar().showMessage(
            "Python snapshot view: graph structure only; executable code generation is Phase 4.",
            6000,
        )

    def show_blueprint_view(self):
        widget = self.workspace.currentWidget()
        if isinstance(widget, CodeEditor):
            key = str(widget.path.resolve())
            view = self.graph_views.get(key)
            if view is not None:
                self.workspace.setCurrentWidget(view)
                return
        view = self._current_blueprint_view()
        if view is not None:
            self.workspace.setCurrentWidget(view)
            return
        self.statusBar().showMessage("No paired Blueprint document is open.", 2500)

    def _open_node_source(self, node):
        if node is None:
            return
        raw_path = node.metadata.get("source_path")
        if not isinstance(raw_path, str) or not raw_path:
            self.statusBar().showMessage("This node has no source-file reference.", 3000)
            return
        candidate = Path(raw_path)
        if not candidate.is_absolute():
            if self.project_root is None:
                self.statusBar().showMessage("Open the owning project first.", 3000)
                return
            candidate = self.project_root / candidate
        if not candidate.is_file() or candidate.suffix != ".py":
            self.statusBar().showMessage("The node's Python source file is unavailable.", 3500)
            return
        self.open_source_file(candidate)
        editor = self.editors.get(str(candidate.resolve()))
        if editor is not None:
            self.workspace.setCurrentWidget(editor)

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
        self._persist_window_state()
        event.accept()
