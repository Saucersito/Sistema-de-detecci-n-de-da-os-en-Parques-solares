from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtCore import Qt

from src.config import display_name


class MetricCard(QFrame):

    def __init__(self, title, value, color):
        super().__init__()

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed
        )
        self.setMinimumHeight(72)

        self.setStyleSheet(f"""
            QFrame {{
                background-color: #202020;
                border: 1px solid #3a3a3a;
                border-radius: 8px;
            }}
            QLabel {{
                border: none;
                background: transparent;
            }}
        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("""
            color: #bdbdbd;
            font-size: 12px;
            font-weight: 600;
        """)

        value_label = QLabel(str(value))
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        value_label.setStyleSheet(f"""
            color: {color};
            font-size: 24px;
            font-weight: 800;
        """)

        layout.addWidget(title_label)
        layout.addWidget(value_label)
        self.setLayout(layout)


class DistributionRow(QWidget):

    def __init__(self, label, value, total, color):
        super().__init__()

        self.value = int(value or 0)
        self.total = max(1, int(total or 0))
        self.percent = (self.value / self.total) * 100
        self.color = color

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed
        )

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        top = QGridLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setColumnStretch(0, 1)

        label_text = QLabel(label)
        label_text.setWordWrap(True)
        label_text.setStyleSheet("""
            color: #f0f0f0;
            font-size: 12px;
            font-weight: 600;
            background: transparent;
            border: none;
        """)

        value_text = QLabel(f"{self.value}  ({self.percent:.1f}%)")
        value_text.setAlignment(Qt.AlignmentFlag.AlignRight)
        value_text.setStyleSheet("""
            color: #bdbdbd;
            font-size: 11px;
            font-weight: 600;
            background: transparent;
            border: none;
        """)

        top.addWidget(label_text, 0, 0)
        top.addWidget(value_text, 0, 1)

        track = QFrame()
        track.setFixedHeight(9)
        track.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed
        )
        track.setStyleSheet("""
            QFrame {
                background-color: #343434;
                border: none;
                border-radius: 4px;
            }
        """)

        track_layout = QVBoxLayout()
        track_layout.setContentsMargins(0, 0, 0, 0)
        track_layout.setSpacing(0)

        self.fill = QFrame()
        self.fill.setFixedHeight(9)
        self.fill.setStyleSheet(f"""
            QFrame {{
                background-color: {color};
                border: none;
                border-radius: 4px;
            }}
        """)

        track_layout.addWidget(self.fill)
        track.setLayout(track_layout)

        layout.addLayout(top)
        layout.addWidget(track)
        self.setLayout(layout)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        width = max(2, int(self.width() * self.percent / 100))
        self.fill.setFixedWidth(width)


class Section(QFrame):

    def __init__(self, title):
        super().__init__()

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed
        )
        self.setStyleSheet("""
            QFrame {
                background-color: #202020;
                border: 1px solid #343434;
                border-radius: 8px;
            }
            QLabel {
                border: none;
                background: transparent;
            }
        """)

        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(12, 12, 12, 12)
        self.layout.setSpacing(10)

        title_label = QLabel(title)
        title_label.setStyleSheet("""
            color: white;
            font-size: 13px;
            font-weight: 800;
        """)

        self.layout.addWidget(title_label)
        self.setLayout(self.layout)

    def add_row(self, widget):
        self.layout.addWidget(widget)


class SidebarMetrics(QWidget):

    def __init__(self, total, ok, fail, paneles=None):
        super().__init__()

        self.total = int(total or 0)
        self.ok = int(ok or 0)
        self.fail = int(fail or 0)
        self.paneles = paneles or []

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title = QLabel("Resumen")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            color: white;
            font-size: 17px;
            font-weight: 800;
            background: transparent;
        """)
        layout.addWidget(title)

        self.maint = sum(
            1 for p in self.paneles
            if isinstance(p, dict)
            and p.get("maintenance_status") == "En mantenimiento"
        )

        layout.addWidget(MetricCard("Total", self.total, "#ffffff"))
        layout.addWidget(MetricCard("Buenos", self.ok, "#00e676"))
        layout.addWidget(MetricCard("Fallos", self.fail, "#ff5252"))
        layout.addWidget(MetricCard("En mantenimiento", self.maint, "#FFA500"))

        general = Section("Distribucion general")

        if self.total > 0:
            general.add_row(
                DistributionRow("Buenos", self.ok, self.total, "#00e676")
            )
            general.add_row(
                DistributionRow("Fallos", self.fail, self.total, "#ff5252")
            )
        else:
            general.add_row(self.create_empty_message("Sin paneles detectados"))

        layout.addWidget(general)

        faults = self.count_faults()
        fault_total = sum(faults.values())
        fault_section = Section("Distribucion de fallos")

        color_map = {
            "Hotspots": "#ff5c8a",
            "GTA": "#42a5f5",
            "String": "#ffca28",
            "suciedad": "#8affc1",
        }

        if fault_total > 0:
            for key, value in faults.items():
                if value <= 0:
                    continue

                fault_section.add_row(
                    DistributionRow(
                        display_name(key),
                        value,
                        fault_total,
                        color_map.get(key, "#cccccc")
                    )
                )
        else:
            fault_section.add_row(
                self.create_empty_message("Sin fallos registrados")
            )

        layout.addWidget(fault_section)
        layout.addStretch()

        self.setLayout(layout)

    def create_empty_message(self, text):
        label = QLabel(text)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setWordWrap(True)
        label.setMinimumHeight(56)
        label.setStyleSheet("""
            QLabel {
                color: #bdbdbd;
                font-size: 12px;
                background-color: #262626;
                border: 1px solid #333333;
                border-radius: 6px;
                padding: 10px;
            }
        """)
        return label

    def count_faults(self):
        counts = {
            "Hotspots": 0,
            "String": 0,
            "GTA": 0,
            "suciedad": 0
        }

        for panel in self.paneles:
            if not isinstance(panel, dict):
                continue

            status = panel.get("status", "Bueno")

            if status in counts:
                counts[status] += 1

        return counts
