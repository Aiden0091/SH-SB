"""Application entry point."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from shsb.desktop.main_window import MainWindow
from shsb.desktop.theme import ThemeManager
from shsb.logging_config import configure_logging


def create_application(argv: list[str] | None = None) -> QApplication:
    application = QApplication.instance()
    if application is None:
        application = QApplication(argv if argv is not None else sys.argv)
    application.setApplicationName("SH-SB")
    application.setOrganizationName("SH-SB")
    ThemeManager.apply(application, "dark")
    return application


def main() -> int:
    configure_logging()
    application = create_application()
    window = MainWindow()
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
