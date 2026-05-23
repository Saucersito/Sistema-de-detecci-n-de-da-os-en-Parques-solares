from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtCore import Qt

from src.services.analysis_worker import Worker
from src.services.dataset_service import save_panels_dataset
from src.viewer.main_window import MainWindow


class LoadingScreen(QWidget):

    def __init__(self, main_app, name, image_path, update_mode=False):
        super().__init__()

        self.main_app = main_app
        self.name = name
        self.image_path = image_path

        self.setStyleSheet("background-color: #1e1e1e;")

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)

        container = QFrame()
        container.setFixedWidth(520)
        container.setStyleSheet("""
            QFrame {
                background-color: #242424;
                border: 1px solid #343434;
                border-radius: 12px;
            }
            QLabel {
                border: none;
                background: transparent;
            }
        """)

        layout = QVBoxLayout()
        layout.setSpacing(14)
        layout.setContentsMargins(26, 24, 26, 24)

        self.title = QLabel("Analizando parque solar")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title.setStyleSheet("""
            color: #ffffff;
            font-size: 20px;
            font-weight: 800;
        """)

        self.label = QLabel("Iniciando...")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet("""
            color: #bdbdbd;
            font-size: 13px;
            font-weight: 600;
        """)

        self.percent_label = QLabel("0%")
        self.percent_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.percent_label.setStyleSheet("""
            color: #19c8f2;
            font-size: 30px;
            font-weight: 900;
        """)

        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(12)
        self.progress.setStyleSheet("""
            QProgressBar {
                background-color: #343434;
                border: none;
                border-radius: 6px;
            }
            QProgressBar::chunk {
                background-color: #19c8f2;
                border-radius: 6px;
            }
        """)

        self.steps = {
            "load": self.create_step("1", "Carga"),
            "detect": self.create_step("2", "Deteccion"),
            "classify": self.create_step("3", "Clasificacion"),
            "save": self.create_step("4", "Guardado"),
        }

        steps_layout = QHBoxLayout()
        steps_layout.setSpacing(8)
        for step in self.steps.values():
            steps_layout.addWidget(step)

        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setFixedHeight(132)
        self.log.setStyleSheet("""
            QTextEdit {
                background-color: #181818;
                color: #cfcfcf;
                border: 1px solid #333333;
                border-radius: 8px;
                padding: 8px;
                font-size: 12px;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 6px;
            }
            QScrollBar::handle:vertical {
                background: #555;
                border-radius: 3px;
            }
        """)

        self.detail_label = QLabel("Preparando recursos...")
        self.detail_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.detail_label.setStyleSheet("""
            color: #8f8f8f;
            font-size: 12px;
        """)

        self.btn_cancel = QPushButton("Cancelar analisis")
        self.btn_cancel.setFixedHeight(38)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #2f2f2f;
                color: #ffffff;
                border: 1px solid #444444;
                border-radius: 8px;
                font-weight: 700;
            }
            QPushButton:hover {
                background-color: #3a3a3a;
            }
            QPushButton:disabled {
                color: #777777;
                background-color: #252525;
            }
        """)
        self.btn_cancel.clicked.connect(self.cancel_analysis)

        layout.addWidget(self.title)
        layout.addWidget(self.label)
        layout.addWidget(self.percent_label)
        layout.addWidget(self.progress)
        layout.addLayout(steps_layout)
        layout.addWidget(self.log)
        layout.addWidget(self.detail_label)
        layout.addWidget(self.btn_cancel)

        container.setLayout(layout)

        main_layout.addStretch()
        main_layout.addWidget(
            container,
            alignment=Qt.AlignmentFlag.AlignCenter
        )
        main_layout.addStretch()

        self.setLayout(main_layout)

        self.worker = Worker(name, image_path)
        self.worker.progress.connect(self.update_progress)
        self.worker.finished.connect(self.finish)
        self.worker.failed.connect(self.fail)
        self.worker.cancelled.connect(self.cancelled)
        self.worker.start()

    def create_step(self, number, text):
        label = QLabel(f"{number}. {text}")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setFixedHeight(28)
        label.setStyleSheet("""
            QLabel {
                color: #8f8f8f;
                background-color: #1f1f1f;
                border: 1px solid #333333;
                border-radius: 6px;
                font-size: 11px;
                font-weight: 700;
            }
        """)
        return label

    def set_step_active(self, key):
        for step_key, label in self.steps.items():
            if step_key == key:
                label.setStyleSheet("""
                    QLabel {
                        color: #101010;
                        background-color: #19c8f2;
                        border: 1px solid #19c8f2;
                        border-radius: 6px;
                        font-size: 11px;
                        font-weight: 800;
                    }
                """)
            else:
                label.setStyleSheet("""
                    QLabel {
                        color: #8f8f8f;
                        background-color: #1f1f1f;
                        border: 1px solid #333333;
                        border-radius: 6px;
                        font-size: 11px;
                        font-weight: 700;
                    }
                """)

    def update_progress(self, msg, val):
        self.label.setText(msg)
        self.progress.setValue(val)
        self.percent_label.setText(f"{int(val)}%")
        self.detail_label.setText(msg)
        self.update_active_step(msg, val)
        self.add_log(msg)

    def update_active_step(self, msg, val):
        text = msg.lower()

        if "cargando" in text or val < 25:
            self.set_step_active("load")
        elif "detect" in text or val < 55:
            self.set_step_active("detect")
        elif "clasific" in text or val < 90:
            self.set_step_active("classify")
        else:
            self.set_step_active("save")

    def add_log(self, text):
        self.log.append(f"- {text}")
        self.log.verticalScrollBar().setValue(
            self.log.verticalScrollBar().maximum()
        )

    def cancel_analysis(self):
        self.btn_cancel.setEnabled(False)
        self.label.setText("Cancelando...")
        self.add_log("Cancelando analisis")
        self.worker.request_cancel()

    def cancelled(self):
        self.progress.setValue(0)
        self.percent_label.setText("0%")
        self.label.setText("Analisis cancelado")
        self.detail_label.setText("Proceso detenido por el usuario")
        self.add_log("Analisis cancelado")
        QMessageBox.information(
            self,
            "Analisis cancelado",
            "El analisis fue cancelado."
        )

        if self.main_app:
            self.main_app.layout.setCurrentIndex(0)

    def fail(self, message):
        self.btn_cancel.setEnabled(False)
        self.label.setText("Error en el analisis")
        self.detail_label.setText("No se pudo completar el proceso")
        self.add_log(message)
        QMessageBox.critical(
            self,
            "Error en el analisis",
            message
        )

        if self.main_app:
            self.main_app.layout.setCurrentIndex(0)

    def finish(self, img, paneles):
        try:
            save_panels_dataset(
                img,
                paneles,
                self.name
            )
        except Exception as e:
            print("Error guardando dataset:", e)

        self.btn_cancel.setEnabled(False)
        self.progress.setValue(100)
        self.percent_label.setText("100%")
        self.set_step_active("save")
        self.detail_label.setText("Analisis completado correctamente")
        self.add_log("Completado")

        viewer = MainWindow(
            img,
            paneles,
            self.main_app,
            self.name,
            self.image_path
        )

        self.main_app.layout.addWidget(viewer)
        self.main_app.layout.setCurrentWidget(viewer)
