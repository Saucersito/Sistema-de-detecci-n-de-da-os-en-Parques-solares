from PyQt6.QtWidgets import QWidget, QStackedLayout
from .home_screen import HomeScreen


class MainApp(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Sistema Paneles")

        self.layout = QStackedLayout()
        self.setLayout(self.layout)

        self.home = HomeScreen(self)
        self.layout.addWidget(self.home)