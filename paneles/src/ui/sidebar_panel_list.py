from PyQt6.QtWidgets import (
    QGraphicsOpacityEffect,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from PyQt6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPropertyAnimation,
    Qt,
)

from src.config import display_name


class SidebarPanelList(QWidget):

    def __init__(self, paneles, on_panel_click):
        super().__init__()

        self.paneles = paneles
        self.on_panel_click = on_panel_click
        self.groups = []

        self.main_layout = QVBoxLayout()
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(8)
        self.setLayout(self.main_layout)

        self.build_ui()

    def build_ui(self):
        grupos = {}

        for panel in self.paneles:
            if not isinstance(panel, dict):
                continue

            estado = panel.get("status", "Bueno")

            if estado != "Bueno":
                grupos.setdefault(estado, []).append(panel)

        # Grupo adicional: paneles en mantenimiento (independiente del status)
        en_mantenimiento = [
            panel for panel in self.paneles
            if isinstance(panel, dict)
            and panel.get("maintenance_status") == "En mantenimiento"
        ]

        if en_mantenimiento:
            grupos["En mantenimiento"] = en_mantenimiento

        for estado, lista in grupos.items():
            header = QPushButton(f"{display_name(estado)}  ▸")
            header.setCheckable(True)
            header.setMinimumHeight(32)
            header.setStyleSheet("""
                QPushButton {
                    text-align: left;
                    padding: 6px 10px;
                    background-color: #303030;
                    border: 1px solid #444444;
                    border-radius: 6px;
                    color: #ffffff;
                    font-weight: 700;
                }
                QPushButton:hover {
                    background-color: #383838;
                    border-color: #555555;
                }
                QPushButton:checked {
                    background-color: #263842;
                    border-color: #19c8f2;
                }
            """)

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setMaximumHeight(0)
            scroll.setMinimumHeight(0)
            scroll.setFrameShape(QScrollArea.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(
                Qt.ScrollBarPolicy.ScrollBarAlwaysOff
            )
            scroll.setStyleSheet("""
                QScrollArea {
                    background-color: #202020;
                    border: 1px solid #343434;
                    border-radius: 6px;
                }
            """)

            opacity = QGraphicsOpacityEffect(scroll)
            opacity.setOpacity(0.0)
            scroll.setGraphicsEffect(opacity)

            container = QWidget()
            sublayout = QVBoxLayout(container)
            sublayout.setContentsMargins(8, 8, 8, 8)
            sublayout.setSpacing(6)

            for panel in lista:
                panel_id = panel.get("id", "N/A")
                btn = QPushButton(f"Panel ID: {panel_id}")
                btn.setMinimumHeight(28)
                btn.setStyleSheet("""
                    QPushButton {
                        text-align: left;
                        background-color: #292929;
                        border: 1px solid #3a3a3a;
                        border-radius: 5px;
                        color: #dddddd;
                        padding: 5px 8px;
                        font-weight: 600;
                    }
                    QPushButton:hover {
                        background-color: #343434;
                        border-color: #19c8f2;
                        color: #ffffff;
                    }
                """)
                btn.clicked.connect(
                    lambda _, selected_panel=panel:
                    self.on_panel_click(selected_panel)
                )
                sublayout.addWidget(btn)

            sublayout.addStretch()
            scroll.setWidget(container)

            height_animation = QPropertyAnimation(scroll, b"maximumHeight")
            height_animation.setDuration(260)
            height_animation.setEasingCurve(QEasingCurve.Type.OutCubic)

            opacity_animation = QPropertyAnimation(opacity, b"opacity")
            opacity_animation.setDuration(180)
            opacity_animation.setEasingCurve(QEasingCurve.Type.OutCubic)

            animation = QParallelAnimationGroup(self)
            animation.addAnimation(height_animation)
            animation.addAnimation(opacity_animation)

            self.groups.append({
                "header": header,
                "scroll": scroll,
                "animation": animation,
                "height_animation": height_animation,
                "opacity_animation": opacity_animation,
                "estado": estado,
            })

            header.toggled.connect(
                lambda checked, current_header=header:
                self.handle_toggle(current_header, checked)
            )

            self.main_layout.addWidget(header)
            self.main_layout.addWidget(scroll)

        self.main_layout.addStretch()

    def handle_toggle(self, active_header, checked):
        for group in self.groups:
            header = group["header"]
            scroll = group["scroll"]
            animation = group["animation"]
            height_animation = group["height_animation"]
            opacity_animation = group["opacity_animation"]
            estado = group["estado"]
            container = scroll.widget()

            animation.stop()

            if header == active_header and checked:
                content_height = container.sizeHint().height()
                max_height = min(content_height, 600)

                header.setText(f"{display_name(estado)}  ▾")

                height_animation.setStartValue(scroll.maximumHeight())
                height_animation.setEndValue(max_height)
                opacity_animation.setStartValue(
                    scroll.graphicsEffect().opacity()
                )
                opacity_animation.setEndValue(1.0)
            else:
                header.setChecked(False)
                header.setText(f"{display_name(estado)}  ▸")

                height_animation.setStartValue(scroll.maximumHeight())
                height_animation.setEndValue(0)
                opacity_animation.setStartValue(
                    scroll.graphicsEffect().opacity()
                )
                opacity_animation.setEndValue(0.0)

            animation.start()
