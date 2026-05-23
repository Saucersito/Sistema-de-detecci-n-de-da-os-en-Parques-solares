from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton,
    QHBoxLayout, QMenu
)

from PyQt6.QtGui import QPixmap, QImage, QAction  # 🔥 IMPORT CORRECTO

from PyQt6.QtCore import Qt
import cv2
import numpy as np

class PanelInfo(QWidget):

    def __init__(self, panel, idx, estado, img_original, paneles, current_idx, viewer=None):
        super().__init__()

        self.setWindowTitle("Panel Info")
        self.setFixedSize(420, 450)

        self.img_original = img_original
        self.viewer = viewer

        # =========================
        # 🔥 FILTRO APLICADO
        # =========================
        self.paneles_all = paneles
        self.paneles = [p for p in paneles if p.get("visible", True)]

        panel_actual = paneles[current_idx]

        if panel_actual in self.paneles:
            self.current_idx = self.paneles.index(panel_actual)
        else:
            self.current_idx = 0

        # =========================
        layout = QVBoxLayout()

        self.title = QLabel()
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.status_label = QLabel()
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # 🔥 BOTÓN EDITAR
        self.btn_edit = QPushButton("Editar estado")
        self.btn_edit.clicked.connect(self.show_edit_menu)

        # =========================
        nav_layout = QHBoxLayout()

        self.btn_prev = QPushButton("<")
        self.btn_next = QPushButton(">")

        self.btn_prev.clicked.connect(self.prev_panel)
        self.btn_next.clicked.connect(self.next_panel)

        nav_layout.addWidget(self.btn_prev)
        nav_layout.addStretch()
        nav_layout.addWidget(self.btn_next)

        # =========================
        layout.addWidget(self.title)
        layout.addWidget(self.image_label)
        layout.addWidget(self.status_label)
        layout.addWidget(self.btn_edit)
        layout.addLayout(nav_layout)

        self.setLayout(layout)

        self.load_panel()

    # =========================
    def load_panel(self):

        if not self.paneles:
            return

        self.p = self.paneles[self.current_idx]

        try:
            estado = self.p.get("status", "OK")

            if "box_points" in self.p:

                pts = np.array(self.p["box_points"], dtype=np.float32)
                rect = cv2.minAreaRect(pts)
                box = cv2.boxPoints(rect)
                box = np.int32(box)

                width = int(rect[1][0])
                height = int(rect[1][1])

                if width == 0 or height == 0:
                    return

                dst_pts = np.array([
                    [0, height - 1],
                    [0, 0],
                    [width - 1, 0],
                    [width - 1, height - 1]
                ], dtype="float32")

                M = cv2.getPerspectiveTransform(box.astype("float32"), dst_pts)
                panel = cv2.warpPerspective(self.img_original, M, (width, height))

            else:
                x1, y1, x2, y2 = map(int, self.p[:4])
                panel = self.img_original[y1:y2, x1:x2]

            if panel is None or panel.size == 0:
                return

            h, w = panel.shape[:2]

            if h > w:
                panel = cv2.rotate(panel, cv2.ROTATE_90_CLOCKWISE)

            panel = cv2.resize(panel, (300, 150))

            rgb = cv2.cvtColor(panel, cv2.COLOR_BGR2RGB)
            h, w = rgb.shape[:2]

            qimg = QImage(rgb.data, w, h, 3 * w, QImage.Format.Format_RGB888)
            self.image_label.setPixmap(QPixmap.fromImage(qimg))

            panel_id = self.p.get("id", self.current_idx + 1)

            self.title.setText(f"PANEL ID: {panel_id:05d}")
            self.status_label.setText(f"Estado: {estado}")

        except Exception as e:
            print("Error cargando panel:", e)

    # =========================
    # 🔥 MENÚ EDITAR ESTADO
    # =========================
    def show_edit_menu(self):

        menu = QMenu(self)

        estados = ["Bueno", "GTA", "Hotspots", "String", "suciedad"]

        for estado in estados:
            action = QAction(estado, self)
            action.triggered.connect(lambda checked, e=estado: self.change_status(e))
            menu.addAction(action)

        menu.exec(self.btn_edit.mapToGlobal(self.btn_edit.rect().bottomLeft()))

    # =========================
    def change_status(self, new_status):

        self.p["status"] = new_status
        self.status_label.setText(f"Estado: {new_status}")

        # 🔥 ACTUALIZA MAPA
        if self.viewer:
            self.viewer.redraw_panels()

    # =========================
    def next_panel(self):

        if not self.paneles:
            return

        self.current_idx = (self.current_idx + 1) % len(self.paneles)
        self.load_panel()

    # =========================
    def prev_panel(self):

        if not self.paneles:
            return

        self.current_idx = (self.current_idx - 1) % len(self.paneles)
        self.load_panel()