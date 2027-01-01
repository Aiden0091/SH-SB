"""VS Code-inspired welcome page and recent-project list for SH-SB."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSettings, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class WelcomePage(QFrame):
    """Start page with project actions and a persistent recent-project list."""

    openProjectRequested = Signal()
    openRecentProjectRequested = Signal(str)
    newProjectRequested = Signal()
    openFileRequested = Signal()
    newBlueprintRequested = Signal()

    SETTINGS_KEY = "workspace/recent_projects"
    MAX_RECENT = 12

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("welcome_page")
        self.setFrameShape(QFrame.Shape.NoFrame)

        root = QHBoxLayout(self)
        root.setContentsMargins(44, 38, 44, 38)
        root.setSpacing(42)

        intro = QVBoxLayout()
        intro.setSpacing(12)
        title = QLabel("SH-SB")
        title.setObjectName("welcome_title")
        subtitle = QLabel("Still Here. Still Building.")
        subtitle.setObjectName("welcome_subtitle")
        description = QLabel(
            "A focused workspace for Python, visual programming and software engineering."
        )
        description.setObjectName("welcome_description")
        description.setWordWrap(True)
        intro.addWidget(title)
        intro.addWidget(subtitle)
        intro.addSpacing(18)
        intro.addWidget(description)
        intro.addSpacing(24)

        self.new_project_button = QPushButton("＋  New Project")
        self.new_project_button.setObjectName("welcome_primary_action")
        self.open_project_button = QPushButton("Open Project…")
        self.open_file_button = QPushButton("Open File…")
        self.new_blueprint_button = QPushButton("New Blueprint")
        for button in (
            self.new_project_button,
            self.open_project_button,
            self.open_file_button,
            self.new_blueprint_button,
        ):
            button.setMinimumHeight(38)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setMaximumWidth(250)
            intro.addWidget(button)
        intro.addStretch(1)
        root.addLayout(intro, 2)

        recent_panel = QFrame()
        recent_panel.setObjectName("welcome_recent_panel")
        recent_layout = QVBoxLayout(recent_panel)
        recent_layout.setContentsMargins(20, 18, 20, 18)
        recent_layout.setSpacing(12)
        recent_title = QLabel("Recent Projects")
        recent_title.setObjectName("welcome_section_title")
        self.recent_projects = QListWidget()
        self.recent_projects.setObjectName("recent_projects")
        self.recent_projects.setAlternatingRowColors(False)
        self.recent_projects.itemActivated.connect(self._open_recent_item)
        self.recent_empty = QLabel("Projects you open will appear here.")
        self.recent_empty.setObjectName("welcome_muted")
        recent_layout.addWidget(recent_title)
        recent_layout.addWidget(self.recent_projects, 1)
        recent_layout.addWidget(self.recent_empty)
        root.addWidget(recent_panel, 3)

        self.new_project_button.clicked.connect(self.newProjectRequested.emit)
        self.open_project_button.clicked.connect(self.openProjectRequested.emit)
        self.open_file_button.clicked.connect(self.openFileRequested.emit)
        self.new_blueprint_button.clicked.connect(self.newBlueprintRequested.emit)
        self.refresh_recent_projects()

    @staticmethod
    def _settings() -> QSettings:
        return QSettings("SH-SB", "SH-SB")

    def refresh_recent_projects(self) -> None:
        settings = self._settings()
        raw = settings.value(self.SETTINGS_KEY, [], type=list)
        recent: list[str] = []
        for entry in raw:
            if not isinstance(entry, str):
                continue
            path = Path(entry).expanduser()
            if path.is_dir():
                resolved = str(path.resolve())
                if resolved not in recent:
                    recent.append(resolved)
        settings.setValue(self.SETTINGS_KEY, recent[: self.MAX_RECENT])
        self.recent_projects.clear()
        for path_text in recent[: self.MAX_RECENT]:
            path = Path(path_text)
            item = QListWidgetItem(path.name or path_text)
            item.setToolTip(path_text)
            item.setData(Qt.ItemDataRole.UserRole, path_text)
            self.recent_projects.addItem(item)
        self.recent_empty.setVisible(not recent)

    def add_recent_project(self, path: str | Path) -> None:
        resolved = str(Path(path).expanduser().resolve())
        settings = self._settings()
        raw = settings.value(self.SETTINGS_KEY, [], type=list)
        recent = [resolved]
        for entry in raw:
            if isinstance(entry, str) and entry != resolved and Path(entry).is_dir():
                recent.append(str(Path(entry).resolve()))
        settings.setValue(self.SETTINGS_KEY, recent[: self.MAX_RECENT])
        self.refresh_recent_projects()

    def _open_recent_item(self, item: QListWidgetItem) -> None:
        path = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(path, str):
            self.openRecentProjectRequested.emit(path)
