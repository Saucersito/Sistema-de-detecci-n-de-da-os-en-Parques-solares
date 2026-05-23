from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame, QScrollArea
from PyQt6.QtCore import Qt


class SidebarUI(QWidget):

    def __init__(self):
        super().__init__()

        self.main_layout = QVBoxLayout()
        self.main_layout.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.scroll.setStyleSheet("""
            QScrollArea { border: none; }

            QScrollBar:vertical {
                background: transparent;
                width: 6px;
            }

            QScrollBar::handle:vertical {
                background: #555;
                border-radius: 3px;
            }

            QScrollBar::handle:vertical:hover {
                background: #888;
            }
        """)

        self.container = QWidget()

        self.layout = QVBoxLayout(self.container)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        self.layout.setSpacing(12)
        self.layout.setContentsMargins(10, 10, 10, 10)

        self.scroll.setWidget(self.container)
        self.main_layout.addWidget(self.scroll)

        self.setLayout(self.main_layout)

    def add_widget(self, widget):
        self.layout.addWidget(widget)

    def create_title(self, text, size=18):
        label = QLabel(text)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet(f"""
            font-size: {size}px;
            font-weight: bold;
            color: white;
        """)
        return label

    def create_card(self, title, value, color):

        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                border: 1px solid {color};
                border-radius: 10px;
                background-color: #1e1e1e;
                padding: 8px;
            }}
        """)

        card.setMinimumWidth(240)
        card.setMaximumWidth(300)

        layout = QVBoxLayout()

        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet(f"""
            color: {color};
            font-size: 13px;
            font-weight: bold;
        """)

        value_label = QLabel(str(value))
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        value_label.setStyleSheet(f"""
            color: {color};
            font-size: 22px;
            font-weight: bold;
        """)

        layout.addWidget(title_label)
        layout.addWidget(value_label)

        card.setLayout(layout)
        return card
