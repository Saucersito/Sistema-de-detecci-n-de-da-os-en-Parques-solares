from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton,
    QLineEdit, QHBoxLayout, QFrame
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap

import cv2

from src.image_loader import load_image


class ProjectForm(QFrame):

    def __init__(self, title_text, show_input=True):
        super().__init__()

        self.setMinimumWidth(500)
        self.setMaximumWidth(800)

        self.setStyleSheet("""
            QFrame {
                background-color: #1e1e1e;
                border-radius: 15px;
                border: 1px solid #333;
            }
        """)

        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(30, 25, 30, 25)

        # =========================
        # HEADER
        # =========================
        header = QHBoxLayout()

        self.btn_back = QPushButton("←")
        self.btn_back.setFixedSize(40, 40)
        self.btn_back.setStyleSheet("""
            QPushButton {
                background-color: #2a2a2a;
                border-radius: 8px;
                font-size: 16px;
            }
            QPushButton:hover {
                background-color: #3a3a3a;
            }
        """)

        header.addWidget(self.btn_back)
        header.addStretch()

        # =========================
        # TITLE
        # =========================
        self.title = QLabel(title_text)
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title.setStyleSheet("""
            font-size: 26px;
            font-weight: bold;
            color: white;
        """)

        # =========================
        # INPUT (opcional)
        # =========================
        self.input_name = None
        if show_input:
            self.input_name = QLineEdit()
            self.input_name.setPlaceholderText("Nombre del proyecto")
            self.input_name.setStyleSheet("""
                QLineEdit {
                    padding: 12px;
                    border-radius: 8px;
                    background-color: #2a2a2a;
                    color: white;
                    border: 1px solid #444;
                }
            """)

        # =========================
        # BOTONES
        # =========================
        self.btn_select = QPushButton("Seleccionar imagen")
        self.btn_select.setMinimumHeight(45)

        self.btn_start = QPushButton("Iniciar")
        self.btn_start.setMinimumHeight(45)

        # =========================
        # PREVIEW
        # =========================
        self.preview = QLabel("📂\n\nArrastrar imagen")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumHeight(200)  # 🔥 MÁS GRANDE

        self.preview.setStyleSheet("""
            QLabel {
                border: 2px dashed #444;
                border-radius: 12px;
                color: #888;
                font-size: 16px;
                padding: 20px;
                background-color: #1a1a1a;
            }
        """)

        # =========================
        # LAYOUT
        # =========================
        layout.addLayout(header)
        layout.addWidget(self.title)

        if self.input_name:
            layout.addWidget(self.input_name)

        layout.addWidget(self.btn_select)
        layout.addWidget(self.preview)
        layout.addWidget(self.btn_start)

        self.setLayout(layout)

    def set_preview_image(self, image_path):
        img = load_image(image_path)

        if img is None:
            self.preview.setPixmap(QPixmap())
            self.preview.setText("No se pudo previsualizar la imagen")
            return

        try:
            if len(img.shape) == 2:
                rgb = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
            else:
                rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

            h, w = rgb.shape[:2]

            qimg = QImage(
                rgb.data,
                w,
                h,
                3 * w,
                QImage.Format.Format_RGB888
            )

            pixmap = QPixmap.fromImage(qimg).scaled(
                self.preview.width() - 30,
                self.preview.height() - 30,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )

            self.preview.setText("")
            self.preview.setPixmap(pixmap)

        except Exception as e:
            print("Error previsualizando imagen:", e)
            self.preview.setPixmap(QPixmap())
            self.preview.setText(image_path.split("/")[-1])
