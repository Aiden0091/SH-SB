# src/shsb/desktop/main_window.py
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMainWindow, QDockWidget, QWidget, QVBoxLayout, QLabel, QTabWidget, QTextEdit

# Import subpanels
from .sidebar import Sidebar
from .console_panel import ConsolePanel
from .properties_panel import PropertiesPanel
from .workspace_area import WorkspaceArea

class MainWindow(QMainWindow):
    """Main application window – desktop shell skeleton."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SH‑SB")
        self.resize(1200, 800)
        self._setup_ui()

    def _setup_ui(self) -> None:
        # Central workspace area – placeholder for future editor or canvas pane
        workspace = WorkspaceArea(self)
        self.setCentralWidget(workspace)

        # Sidebar dock – holds tools / navigation
        sidebar = QDockWidget("Sidebar", self)
        sidebar.setWidget(Sidebar(self))
        sidebar.setFeatures(QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable)
        self.addDockWidget(Qt.LeftDockWidgetArea, sidebar)

        # Console dock – logs and output
        console = QDockWidget("Console", self)
        console.setWidget(ConsolePanel(self))
        console.setFeatures(QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable)
        self.addDockWidget(Qt.BottomDockWidgetArea, console)

        # Properties dock – selected item attributes
        props = QDockWidget("Properties", self)
        props.setWidget(PropertiesPanel(self))
        props.setFeatures(QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable)
        self.addDockWidget(Qt.RightDockWidgetArea, props)

        # Status bar
        self.statusBar().showMessage("Ready")

# ---------------------------------------------------------------------------
# Minimal placeholder panels
# ---------------------------------------------------------------------------

# Sidebar – simple placeholder
class Sidebar(QWidget):
    def __init__(self, parent: QMainWindow | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Tools / Navigation\n(placeholder)"))
        layout.addStretch()

# Console panel – read‑only text edit
class ConsolePanel(QTextEdit):
    def __init__(self, parent: QMainWindow | None = None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setPlainText("Console output – placeholder\nReady...")

# Properties panel – simple label placeholder
class PropertiesPanel(QWidget):
    def __init__(self, parent: QMainWindow | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Properties of selected item\n(placeholder)"))
        layout.addStretch()

# Workspace area – uses tab widget to simulate multiple workspaces
class WorkspaceArea(QTabWidget):
    def __init__(self, parent: QMainWindow | None = None):
        super().__init__(parent)
        self.setTabsClosable(True)
        self.setMovable(True)
        self.add_tab("Project1")

    def add_tab(self, title: str) -> None:
        widget = QWidget()
        widget.setLayout(QVBoxLayout())
        widget.layout().addWidget(QLabel(f"Workspace: {title}\n(placeholder)"))
        widget.layout().addStretch()
        self.addTab(widget, title)
