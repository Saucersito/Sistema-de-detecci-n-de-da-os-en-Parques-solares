import sys
from PyQt6.QtWidgets import QApplication
from src.ui.main_app import MainApp
from src.ui.styles import APP_STYLE


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(APP_STYLE)
    window = MainApp()
    window.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
