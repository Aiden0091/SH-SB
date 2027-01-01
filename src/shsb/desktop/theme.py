"""Cohesive dark and light visual system for SH-SB."""

from PySide6.QtWidgets import QApplication


class ThemeManager:
    THEMES = {
        "dark": """
            QWidget { background:#171b22; color:#dce4ef; font-size:9pt; }
            QMainWindow,QMenuBar { background:#171b22; }
            QMenuBar { border-bottom:1px solid #303a48; padding:3px 8px; }
            QMenuBar::item { padding:6px 12px; border-radius:5px; }
            QMenuBar::item:selected,QMenu::item:selected { background:#2b394b; }
            QMenu { background:#202833; border:1px solid #3b4a5e; padding:5px; }
            QMenu::item { padding:7px 24px; border-radius:4px; }
            QToolBar { background:#202833; border:0; border-bottom:1px solid #303a48; spacing:5px; padding:5px; }
            QToolButton { background:#2a3543; border:1px solid #3a485a; border-radius:5px; padding:6px 11px; }
            QToolButton:hover { background:#35465a; border-color:#6485a8; }
            QDockWidget { border:1px solid #303a48; }
            QDockWidget::title { background:#222b36; color:#aebdd0; padding:8px 10px; border-bottom:1px solid #354253; font-weight:600; }
            QTabWidget::pane { border:1px solid #303a48; background:#171b22; }
            QTabBar::tab { background:#202833; color:#9eacbd; padding:9px 15px; border:0; border-right:1px solid #303a48; }
            QTabBar::tab:selected { background:#293747; color:#f1f5fa; border-top:2px solid #54b6d7; }
            QTabBar::tab:hover { background:#2b3948; }
            QTreeWidget,QListWidget,QPlainTextEdit { background:#1b222c; border:0; selection-background-color:#34506a; outline:0; }
            QTreeWidget::item,QListWidget::item { padding:6px 5px; margin:1px 3px; border-radius:4px; }
            QTreeWidget::item:hover,QListWidget::item:hover { background:#293747; }
            QTreeWidget::item:selected,QListWidget::item:selected { background:#30465c; color:#fff; }
            QLineEdit { background:#1b222c; border:1px solid #3b4a5c; border-radius:5px; padding:7px; }
            QLineEdit:focus { border-color:#56b5d5; }
            QStatusBar { background:#202833; color:#a9b8c9; border-top:1px solid #303a48; }
            QScrollBar:vertical { background:#1b222c; width:10px; margin:0; }
            QScrollBar::handle:vertical { background:#435367; min-height:25px; border-radius:4px; }
            QScrollBar:horizontal { background:#1b222c; height:10px; margin:0; }
            QScrollBar::handle:horizontal { background:#435367; min-width:25px; border-radius:4px; }
            QFrame#welcome_page { background:#171b22; }
            QLabel#welcome_title { font-size:42pt; font-weight:750; color:#f3f6fb; }
            QLabel#welcome_subtitle { font-size:15pt; color:#8fa8c1; }
            QLabel#welcome_description { color:#9eacbd; font-size:10pt; max-width:360px; }
            QFrame#welcome_recent_panel { background:#202833; border:1px solid #354456; border-radius:12px; }
            QLabel#welcome_section_title { color:#e7edf5; font-size:12pt; font-weight:650; }
            QLabel#welcome_muted { color:#8091a4; padding:6px; }
            QPushButton { text-align:left; background:#263343; border:1px solid #3a4a5e; border-radius:7px; padding:9px 14px; }
            QPushButton:hover { background:#30465d; border-color:#5b84aa; }
            QPushButton#welcome_primary_action { background:#226b8a; border-color:#347f9e; color:#ffffff; font-weight:650; }
            QPushButton#welcome_primary_action:hover { background:#2c7d9e; }
        """,
        "light": """
            QWidget { background:#f2f5f9; color:#253244; font-size:9pt; }
            QMainWindow,QMenuBar { background:#f8fafc; }
            QMenuBar { border-bottom:1px solid #d8e0e9; padding:3px 8px; }
            QMenuBar::item { padding:6px 12px; border-radius:5px; }
            QMenuBar::item:selected,QMenu::item:selected { background:#dce9f5; }
            QMenu { background:#fff; border:1px solid #d5dee8; padding:5px; }
            QMenu::item { padding:7px 24px; border-radius:4px; }
            QToolBar { background:#edf2f7; border:0; border-bottom:1px solid #d7e0e9; spacing:5px; padding:5px; }
            QToolButton { background:#fff; border:1px solid #d4dee9; border-radius:5px; padding:6px 11px; }
            QToolButton:hover { background:#e4edf6; border-color:#94aec8; }
            QDockWidget { border:1px solid #d7e0e9; }
            QDockWidget::title { background:#e7edf4; color:#42536a; padding:8px 10px; border-bottom:1px solid #d5dee8; font-weight:600; }
            QTabWidget::pane { border:1px solid #d5dee8; background:#fff; }
            QTabBar::tab { background:#e9eef4; color:#627187; padding:9px 15px; border:0; border-right:1px solid #d5dee8; }
            QTabBar::tab:selected { background:#fff; color:#20344b; border-top:2px solid #268db2; }
            QTabBar::tab:hover { background:#dce6f0; }
            QTreeWidget,QListWidget,QPlainTextEdit { background:#fff; border:0; selection-background-color:#c9dfef; outline:0; }
            QTreeWidget::item,QListWidget::item { padding:6px 5px; margin:1px 3px; border-radius:4px; }
            QTreeWidget::item:hover,QListWidget::item:hover { background:#e8f0f7; }
            QTreeWidget::item:selected,QListWidget::item:selected { background:#d2e4f2; color:#1e3851; }
            QLineEdit { background:#fff; border:1px solid #cbd6e2; border-radius:5px; padding:7px; }
            QLineEdit:focus { border-color:#268db2; }
            QStatusBar { background:#e9eef4; color:#52647a; border-top:1px solid #d5dee8; }
            QScrollBar:vertical { background:#edf1f5; width:10px; margin:0; }
            QScrollBar::handle:vertical { background:#b7c5d4; min-height:25px; border-radius:4px; }
            QScrollBar:horizontal { background:#edf1f5; height:10px; margin:0; }
            QScrollBar::handle:horizontal { background:#b7c5d4; min-width:25px; border-radius:4px; }
            QFrame#welcome_page { background:#f8fafc; }
            QLabel#welcome_title { font-size:42pt; font-weight:750; color:#1f3247; }
            QLabel#welcome_subtitle { font-size:15pt; color:#52718d; }
            QLabel#welcome_description { color:#66788e; font-size:10pt; max-width:360px; }
            QFrame#welcome_recent_panel { background:#ffffff; border:1px solid #d5dee8; border-radius:12px; }
            QLabel#welcome_section_title { color:#273c52; font-size:12pt; font-weight:650; }
            QLabel#welcome_muted { color:#8391a2; padding:6px; }
            QPushButton { text-align:left; background:#edf2f7; border:1px solid #d4dee9; border-radius:7px; padding:9px 14px; }
            QPushButton:hover { background:#e0eaf3; border-color:#a8bfd4; }
            QPushButton#welcome_primary_action { background:#287ca0; border-color:#287ca0; color:#ffffff; font-weight:650; }
            QPushButton#welcome_primary_action:hover { background:#226b8a; }
        """,
    }

    @classmethod
    def apply(cls, app: QApplication, name: str) -> None:
        if name not in cls.THEMES:
            raise ValueError("Unknown theme: " + name)
        app.setStyleSheet(cls.THEMES[name])
