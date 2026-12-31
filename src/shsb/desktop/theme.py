"""Application theme manager."""

from PySide6.QtWidgets import QApplication


class ThemeManager:
    THEMES = {
        "dark": "QWidget{background:#20242b;color:#e7eaf0;} QDockWidget::title{background:#303845;padding:6px;} QTabBar::tab{padding:7px;background:#303845;}",
        "light": "QWidget{background:#f4f6f9;color:#202631;} QDockWidget::title{background:#e1e6ed;padding:6px;} QTabBar::tab{padding:7px;background:#e1e6ed;}",
    }

    @classmethod
    def apply(cls, app: QApplication, name: str) -> None:
        if name not in cls.THEMES:
            raise ValueError(f"Unknown theme: {name}")
        app.setStyleSheet(cls.THEMES[name])
