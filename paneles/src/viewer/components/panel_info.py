from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton,
    QHBoxLayout, QMenu, QTextEdit
)
from PyQt6.QtGui import QPixmap, QImage, QAction
from PyQt6.QtCore import Qt
import cv2
import numpy as np
from datetime import datetime

from src.services.api_client import update_panel_maintenance


class PanelInfo(QWidget):

    def __init__(self, panel, idx, estado, img_original, paneles, current_idx, viewer=None):
        super().__init__()

        self.setWindowTitle("Panel Info")
        self.setFixedSize(420, 575)

        self.img_original = img_original
        self.viewer = viewer

        self.paneles_all = paneles
        self.paneles = [
            p for p in paneles
            if isinstance(p, dict) and p.get("visible", True)
        ]

        panel_actual = paneles[current_idx]

        self.current_idx = 0
        for i, p in enumerate(self.paneles):
            if p is panel_actual:
                self.current_idx = i
                break

        layout = QVBoxLayout()
        layout.setContentsMargins(20, 15, 20, 15)
        layout.setSpacing(12)

        self.title = QLabel()
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title.setStyleSheet("""
            font-size: 16px;
            font-weight: bold;
            color: #ffffff;
        """)

        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setStyleSheet("""
            background-color: #2a2a2a;
            border-radius: 8px;
            padding: 6px;
        """)

        self.status_label = QLabel()
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_edit = QPushButton("Editar estado")
        self.btn_edit.clicked.connect(self.show_edit_menu)

        self.btn_maintenance = QPushButton()
        self.btn_maintenance.setFixedHeight(36)
        self.btn_maintenance.clicked.connect(self.toggle_maintenance)

        self.history_title = QLabel("Historial de mantenimiento")
        self.history_title.setStyleSheet("""
            color: #d8d8d8;
            font-size: 12px;
            font-weight: bold;
        """)

        self.history_box = QTextEdit()
        self.history_box.setReadOnly(True)
        self.history_box.setFixedHeight(86)
        self.history_box.setStyleSheet("""
            QTextEdit {
                background-color: #181818;
                color: #cfcfcf;
                border: 1px solid #333333;
                border-radius: 8px;
                padding: 7px;
                font-size: 11px;
            }
        """)

        nav_layout = QHBoxLayout()

        self.btn_prev = QPushButton("<")
        self.btn_next = QPushButton(">")

        self.btn_prev.setFixedSize(50, 30)
        self.btn_next.setFixedSize(50, 30)

        self.btn_prev.clicked.connect(self.prev_panel)
        self.btn_next.clicked.connect(self.next_panel)

        nav_layout.addWidget(self.btn_prev)
        nav_layout.addStretch()
        nav_layout.addWidget(self.btn_next)

        layout.addWidget(self.title)
        layout.addWidget(self.image_label)
        layout.addWidget(self.status_label)
        layout.addWidget(self.btn_edit)
        layout.addWidget(self.btn_maintenance)
        layout.addWidget(self.history_title)
        layout.addWidget(self.history_box)
        layout.addLayout(nav_layout)

        self.setLayout(layout)

        self.setStyleSheet("""
            QWidget {
                background-color: #1e1e1e;
                color: white;
            }
            QPushButton {
                background-color: #2f2f2f;
                color: white;
                border-radius: 6px;
                padding: 6px;
            }
            QPushButton:hover {
                background-color: #444;
            }
        """)

        self.load_panel()

    def is_fault_panel(self):
        return self.p.get("status", "Bueno") != "Bueno"

    def maintenance_history(self):
        history = self.p.get("maintenance_history", [])
        return history if isinstance(history, list) else []

    def add_history_event(self, action):
        history = self.maintenance_history()
        history.append({
            "action": action,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        self.p["maintenance_history"] = history
        return history

    def load_panel(self):
        if not self.paneles:
            return

        self.p = self.paneles[self.current_idx]

        try:
            estado = self.p.get("status", "Bueno")

            color_map = {
                "Bueno": "#00ff88",
                "Hotspots": "#ff4444",
                "GTA": "#ff8844",
                "String": "#44ccff",
                "suciedad": "#dddd44"
            }

            color = color_map.get(estado, "white")

            self.status_label.setStyleSheet(f"""
                font-size: 14px;
                font-weight: bold;
                color: {color};
            """)

            pts = self.p.get("box_points")

            if pts is not None:
                pts = np.array(pts, dtype=np.float32)

                if pts.ndim != 2 or pts.shape[0] < 4 or pts.shape[1] != 2:
                    return

                rect = cv2.minAreaRect(pts)
                box = cv2.boxPoints(rect).astype("float32")

                width = max(1, int(rect[1][0]))
                height = max(1, int(rect[1][1]))

                dst_pts = np.array([
                    [0, height - 1],
                    [0, 0],
                    [width - 1, 0],
                    [width - 1, height - 1]
                ], dtype="float32")

                M = cv2.getPerspectiveTransform(box, dst_pts)
                panel = cv2.warpPerspective(
                    self.img_original,
                    M,
                    (width, height)
                )

            else:
                x1 = int(self.p.get("x1", 0))
                y1 = int(self.p.get("y1", 0))
                x2 = int(self.p.get("x2", 0))
                y2 = int(self.p.get("y2", 0))
                panel = self.img_original[y1:y2, x1:x2]

            if panel is None or panel.size == 0:
                return

            h, w = panel.shape[:2]

            if h > w:
                panel = cv2.rotate(panel, cv2.ROTATE_90_CLOCKWISE)

            panel = cv2.resize(panel, (300, 150))

            rgb = cv2.cvtColor(panel, cv2.COLOR_BGR2RGB)
            h, w = rgb.shape[:2]

            qimg = QImage(
                rgb.data,
                w,
                h,
                3 * w,
                QImage.Format.Format_RGB888
            )

            self.image_label.setPixmap(QPixmap.fromImage(qimg))

            panel_id = self.p.get("id", self.current_idx + 1)

            self.title.setText(f"PANEL ID: {int(panel_id):05d}")
            self.status_label.setText(f"Estado: {estado}")
            self.update_maintenance_ui()

        except Exception as e:
            print("Error cargando panel:", e)

    def update_maintenance_ui(self):
        history = self.maintenance_history()
        maintenance_status = self.p.get("maintenance_status")

        if self.is_fault_panel():
            self.btn_maintenance.show()
            if maintenance_status == "En mantenimiento":
                self.btn_maintenance.setText("Marcar como arreglado")
                self.btn_maintenance.setStyleSheet("""
                    QPushButton {
                        background-color: #1f5f3a;
                        border: 1px solid #23c46b;
                        color: white;
                        border-radius: 6px;
                        font-weight: bold;
                    }
                    QPushButton:hover {
                        background-color: #267346;
                    }
                """)
            else:
                self.btn_maintenance.setText("Enviar a mantenimiento")
                self.btn_maintenance.setStyleSheet("""
                    QPushButton {
                        background-color: #513c16;
                        border: 1px solid #d49828;
                        color: white;
                        border-radius: 6px;
                        font-weight: bold;
                    }
                    QPushButton:hover {
                        background-color: #684d1d;
                    }
                """)
        else:
            self.btn_maintenance.hide()

        if history:
            lines = [
                f"- {item.get('date', '')} | {item.get('action', '')}"
                for item in history
            ]
            self.history_box.setText("\n".join(lines))
        else:
            self.history_box.setText("Sin movimientos registrados.")

    def show_edit_menu(self):
        menu = QMenu(self)

        estados = ["Bueno", "GTA", "Hotspots", "String", "suciedad"]

        for estado in estados:
            action = QAction(estado, self)
            action.triggered.connect(
                lambda checked, e=estado: self.change_status(e)
            )
            menu.addAction(action)

        menu.exec(self.btn_edit.mapToGlobal(self.btn_edit.rect().bottomLeft()))

    def change_status(self, new_status):
        self.p["status"] = new_status
        self.load_panel()

        if self.viewer:
            self.viewer.redraw_panels()

    def toggle_maintenance(self):
        panel_id = self.p.get("id", self.current_idx + 1)
        current = self.p.get("maintenance_status")

        if current == "En mantenimiento":
            self.p["maintenance_status"] = "Arreglado"
            self.p["status"] = "Bueno"
            history = self.add_history_event("Marcado como arreglado")
        else:
            self.p["maintenance_status"] = "En mantenimiento"
            history = self.add_history_event("Enviado a mantenimiento")

        main_window = getattr(self.viewer, "main_window", None)
        project_name = getattr(main_window, "project_name", "")

        if main_window:
            main_window.save_local_panel_state()

        if project_name:
            ok, message = update_panel_maintenance(
                project_name,
                panel_id,
                self.p.get("maintenance_status"),
                history,
                status=self.p.get("status"),
                db_id=self.p.get("db_id"),
            )
            if not ok:
                print(
                    "Mantenimiento guardado en cache local; "
                    f"backend no actualizo: {message}"
                )

        self.load_panel()

        if self.viewer:
            self.viewer.redraw_panels()

    def next_panel(self):
        if not self.paneles:
            return

        self.current_idx = (self.current_idx + 1) % len(self.paneles)
        self.load_panel()

    def prev_panel(self):
        if not self.paneles:
            return

        self.current_idx = (self.current_idx - 1) % len(self.paneles)
        self.load_panel()
