"""Bilgi Yarışması İstemci Başlatıcı (Modüler PyQt6 Mimarisi)."""

import sys
from PyQt6.QtWidgets import QApplication

from client_app.main_window import QuizClientWindow
from client_app.theme import APP_STYLESHEET


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyleSheet(APP_STYLESHEET)
    window = QuizClientWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
