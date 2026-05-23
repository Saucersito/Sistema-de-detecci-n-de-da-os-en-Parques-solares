from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QListWidget, QLabel, QFrame
)
from PyQt6.QtCore import Qt


class MainLayout(QWidget):

    def __init__(self, sidebar, viewer, paneles, get_status):
        super().__init__()

        main_layout = QHBoxLayout()
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 8, 10, 10)

        self.sidebar = sidebar
        self.sidebar.setMinimumWidth(260)
        self.sidebar.setMaximumWidth(320)
        self.sidebar.hide()

        self.left_layout = QVBoxLayout()
        self.left_layout.setSpacing(10)
        toolbar = QHBoxLayout()
        toolbar.setSpacing(14)

        self.btn_menu = QPushButton("☰")
        self.btn_home = QPushButton("Home")
        self.btn_update = QPushButton("Actualizar")
        self.btn_geo = QPushButton("Geolocalización")
        self.btn_filter = QPushButton("Filtros")
        self.btn_report = QPushButton("Exportar informe PDF")

        for btn in [
            self.btn_menu,
            self.btn_home,
            self.btn_update,
            self.btn_geo,
            self.btn_filter,
            self.btn_report
        ]:
            btn.setMinimumHeight(28)

        toolbar.addWidget(self.btn_menu)
        toolbar.addWidget(self.btn_home)
        toolbar.addWidget(self.btn_update)
        toolbar.addWidget(self.btn_geo)
        toolbar.addWidget(self.btn_filter)
        toolbar.addWidget(self.btn_report)
        toolbar.addStretch()

        self.center_widget = viewer

        self.left_layout.addLayout(toolbar)
        self.left_layout.addWidget(self.center_widget)

        right_container = QFrame()
        right_container.setStyleSheet("""
            QFrame {
                background-color: #242424;
                border: 1px solid #343434;
                border-radius: 8px;
            }
        """)

        right_container.setMinimumWidth(180)
        right_container.setMaximumWidth(250)

        self.container_layout = QVBoxLayout()
        self.container_layout.setContentsMargins(10, 10, 10, 10)
        self.container_layout.setSpacing(10)

        fail_count = sum(1 for p in viewer.paneles if get_status(p) != "Bueno")

        self.title = QLabel(f"Paneles con fallo ({fail_count})")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title.setStyleSheet("""
            color: white;
            font-size: 13px;
            font-weight: 800;
            background: transparent;
            border: none;
        """)

        self.lista = QListWidget()

        self.container_layout.addWidget(self.title)
        self.container_layout.addWidget(self.lista)

        right_container.setLayout(self.container_layout)

        main_layout.addWidget(self.sidebar, 0)
        main_layout.addLayout(self.left_layout, 1)
        main_layout.addWidget(right_container, 0)

        self.setLayout(main_layout)

    def set_center_widget(self, widget):
        self.left_layout.replaceWidget(self.center_widget, widget)
        self.center_widget.hide()
        self.center_widget = widget
        self.center_widget.show()
