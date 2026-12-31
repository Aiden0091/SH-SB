"""Main entry point for SH- SB application."""

import sys
from PySide6.QtWidgets import QApplication, QMainWindow, QLabel

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SH-SB")
        # Simple central widget, will be replaced by actual editor
        label = QLabel("Welcome to SH-SB Desktop Shell")
        self.setCentralWidget(label)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
