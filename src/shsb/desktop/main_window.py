"""Professional hybrid IDE shell: project explorer, graph workspace and source tabs."""
from __future__ import annotations
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QDockWidget, QFileDialog, QLabel, QMainWindow, QMessageBox, QPlainTextEdit,
    QTabWidget, QToolBar, QWidget,
)
from shsb.core.graph import GraphStore
from shsb.desktop.canvas import CanvasScene, CanvasView, NodePalette
from shsb.desktop.code_editor import CodeEditor
from shsb.desktop.node_inspector import NodeInspector
from shsb.desktop.project_explorer import ProjectExplorer
from shsb.desktop.theme import ThemeManager

class WorkspaceArea(QTabWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setObjectName("workspace_tabs")
        self.setTabsClosable(True)
        self.setMovable(True)
        self.tabCloseRequested.connect(self.close_tab)
        self.new_workspace()

    def new_workspace(self):
        view=CanvasView(parent=self)
        index=self.addTab(view,"Graph • Workspace")
        self.setCurrentIndex(index)
        return view

    def current_canvas(self):
        widget=self.currentWidget()
        return widget if isinstance(widget,CanvasView) else None

    def close_tab(self,index):
        if self.count()>1:
            widget=self.widget(index)
            self.removeTab(index)
            widget.deleteLater()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SH-SB — Hybrid IDE")
        self.resize(1600,1000)
        self.project_root=None
        self.workspace=WorkspaceArea(self)
        self.setCentralWidget(self.workspace)
        self.project_explorer=ProjectExplorer()
        self.project_explorer.on_file_open=self.open_source_file
        self.project_dock=self._dock("Project Explorer",self.project_explorer,Qt.DockWidgetArea.LeftDockWidgetArea)
        self.sidebar_dock=self.project_dock
        self.node_palette=NodePalette()
        self.palette_dock=self._dock("Node Library",self.node_palette,Qt.DockWidgetArea.LeftDockWidgetArea)
        self.node_palette_dock=self.palette_dock
        self.splitDockWidget(self.project_dock,self.palette_dock,Qt.Orientation.Vertical)
        self.properties=NodeInspector()
        self.properties_dock=self._dock("Inspector",self.properties,Qt.DockWidgetArea.RightDockWidgetArea)
        self.console=QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setObjectName("output_console")
        self.console.appendPlainText("SH-SB Hybrid IDE ready.")
        self.console_dock=self._dock("Output",self.console,Qt.DockWidgetArea.BottomDockWidgetArea)
        self.workspace.currentChanged.connect(self._sync_inspector)
        self._menus()
        self._toolbar()
        self.statusBar().showMessage("Ready • Open a project or create a graph")
        self.theme="dark"

    def _dock(self,title,widget,area):
        dock=QDockWidget(title,self)
        dock.setObjectName("dock_"+title.lower().replace(" ","_"))
        dock.setWidget(widget)
        dock.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetMovable|QDockWidget.DockWidgetFeature.DockWidgetFloatable)
        self.addDockWidget(area,dock)
        return dock

    def _action(self,menu,text,shortcut,callback):
        action=QAction(text,self)
        if shortcut: action.setShortcut(shortcut)
        action.triggered.connect(callback)
        menu.addAction(action)
        return action

    def _menus(self):
        file_menu=self.menuBar().addMenu("File")
        self._action(file_menu,"Open Project…","Ctrl+Shift+O",self.open_project)
        self._action(file_menu,"Open File…","Ctrl+O",self.open_file_dialog)
        self._action(file_menu,"Save File","Ctrl+S",self.save_current_file)
        self._action(file_menu,"New Graph Workspace","Ctrl+N",self.workspace.new_workspace)
        file_menu.addSeparator()
        self._action(file_menu,"Exit","Alt+F4",self.close)
        graph=self.menuBar().addMenu("Graph")
        self._action(graph,"Add Node","Ctrl+Shift+N",self.add_node)
        self._action(graph,"Group Selected","Ctrl+G",self.group_selected)
        self._action(graph,"Delete Selected","Delete",self.delete_selected)
        self._action(graph,"Undo","Ctrl+Z",self.undo)
        self._action(graph,"Redo","Ctrl+Y",self.redo)
        view=self.menuBar().addMenu("View")
        theme=view.addMenu("Theme")
        for name in ("dark","light"):
            self._action(theme,name.title(),"",lambda checked=False,n=name:self.set_theme(n))
        language=view.addMenu("Language")
        self._action(language,"English","",lambda:self.set_language("en"))
        self._action(language,"فارسی","",lambda:self.set_language("fa"))
        panels=view.addMenu("Panels")
        for dock in (self.project_dock,self.palette_dock,self.properties_dock,self.console_dock):
            self._action(panels,dock.windowTitle(),"",lambda checked=False,d=dock:d.setVisible(not d.isVisible()))

    def _toolbar(self):
        bar=QToolBar("Main Toolbar",self)
        bar.setObjectName("main_toolbar")
        bar.setMovable(False)
        self.addToolBar(bar)
        for text,slot in (("Open Project",self.open_project),("Save",self.save_current_file),("New Graph",self.workspace.new_workspace),("Add Node",self.add_node)):
            action=QAction(text,self)
            action.triggered.connect(slot)
            bar.addAction(action)

    def _sync_inspector(self,index=None):
        view=self.workspace.current_canvas()
        if view is None:
            self.properties.inspect(None)
            return
        scene=view.canvas_scene
        scene.selectionChanged.connect(self._inspect_selection)
        self._inspect_selection()

    def _inspect_selection(self):
        view=self.workspace.current_canvas()
        if view is None: return
        selected=[item for item in view.canvas_scene.selectedItems() if hasattr(item,"node_id")]
        node=view.canvas_scene.graph.nodes.get(selected[0].node_id) if len(selected)==1 else None
        self.properties.inspect(node)

    def open_project(self):
        directory=QFileDialog.getExistingDirectory(self,"Open Project",str(self.project_root or Path.home()))
        if not directory: return
        try:
            self.project_root=Path(directory)
            self.project_explorer.set_project(self.project_root)
            self.setWindowTitle("SH-SB — "+self.project_root.name)
            self.console.appendPlainText("Opened project: "+str(self.project_root))
            self.statusBar().showMessage("Project opened",2500)
        except (OSError,ValueError) as error:
            QMessageBox.critical(self,"Project open failed",str(error))

    def open_file_dialog(self):
        path,_=QFileDialog.getOpenFileName(self,"Open Source File",str(self.project_root or Path.home()),"Source and text files (*.py *.md *.toml *.json *.txt)")
        if path: self.open_source_file(Path(path))

    def open_source_file(self,path:Path):
        try:
            editor=CodeEditor(path,self.workspace)
            index=self.workspace.addTab(editor,path.name+" • Code")
            self.workspace.setCurrentIndex(index)
            self.console.appendPlainText("Opened source: "+str(path))
        except (OSError,UnicodeError) as error:
            QMessageBox.critical(self,"File open failed",str(error))

    def save_current_file(self):
        widget=self.workspace.currentWidget()
        if isinstance(widget,CodeEditor):
            try:
                widget.save()
                self.console.appendPlainText("Saved: "+str(widget.path))
                self.statusBar().showMessage("File saved",2000)
            except OSError as error:
                QMessageBox.critical(self,"Save failed",str(error))
        else:
            self.save_graph()

    def add_node(self):
        view=self.workspace.current_canvas()
        if view is None:
            view=self.workspace.new_workspace()
        node=view.canvas_scene.add_node(view.mapToScene(view.viewport().rect().center()))
        self.console.appendPlainText("Added node "+node.id[:8])

    def group_selected(self):
        view=self.workspace.current_canvas()
        if view and not view.canvas_scene.group_selected():
            self.statusBar().showMessage("Select at least two nodes.",2500)

    def delete_selected(self):
        view=self.workspace.current_canvas()
        if view:
            count=view.canvas_scene.delete_selected()
            self.statusBar().showMessage("Deleted "+str(count)+" node(s)",2000)

    def undo(self):
        view=self.workspace.current_canvas()
        if view: view.canvas_scene.undo()

    def redo(self):
        view=self.workspace.current_canvas()
        if view: view.canvas_scene.redo()

    def save_graph(self):
        view=self.workspace.current_canvas()
        if view is None: return
        path,_=QFileDialog.getSaveFileName(self,"Save Graph","","SH-SB Graph (*.json)")
        if path:
            try:
                GraphStore.save(view.canvas_scene.graph,Path(path))
                self.console.appendPlainText("Saved graph: "+path)
            except (OSError,ValueError) as error:
                QMessageBox.critical(self,"Graph save failed",str(error))

    def set_theme(self,name):
        from PySide6.QtWidgets import QApplication
        app=QApplication.instance()
        if app is not None:
            ThemeManager.apply(app,name)
            self.theme=name

    def set_language(self,language):
        from PySide6.QtWidgets import QApplication
        app=QApplication.instance()
        if app is not None:
            app.setLayoutDirection(Qt.LayoutDirection.RightToLeft if language=="fa" else Qt.LayoutDirection.LeftToRight)
        self.statusBar().showMessage("زبان فارسی فعال شد." if language=="fa" else "English enabled.",2500)
