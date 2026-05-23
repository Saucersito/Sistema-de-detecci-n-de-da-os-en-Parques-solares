from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton,
    QHBoxLayout, QFrame, QInputDialog, QMessageBox,
    QGridLayout, QStyle
)
from PyQt6.QtCore import Qt

from .new_project_screen import NewProjectScreen
from src.viewer.main_window import MainWindow
from src.services.api_client import (
    get_projects,
    get_project_detail,
    update_project,
    delete_project,
    send_analysis
)
from src.image_loader import load_image
from src.services.georef_service import enrich_panels_with_gps
from src.services.analysis_cache import load_cached_panels, delete_cached_panels
from src.services.panel_payload import build_backend_payloads


class HomeScreen(QWidget):

    def __init__(self, main_app):
        super().__init__()

        self.main_app = main_app
        self.cards = []
        self._first_load_done = False

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(60, 40, 60, 40)

        # 🔥 menos separación entre secciones
        main_layout.setSpacing(5)

        self.top_container = self._build_top_section()
        self.bottom_container = self._build_bottom_section()

        main_layout.addWidget(self.top_container, 2)
        main_layout.addWidget(self.bottom_container, 3)

        self.setLayout(main_layout)

        self.load_projects()

    # ==============================
    # 🔼 TOP
    # ==============================
    def _build_top_section(self):

        container = QWidget()
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title = QLabel("Sistema inteligente de inspección\n de paneles solares")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 32px; font-weight: bold; color: white;")

        subtitle = QLabel("Visión por computadora + Inteligencia Artificial")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("font-size: 18px; color: #bbbbbb;")

        btn = QPushButton("Analizar parque solar")
        btn.setFixedWidth(320)
        btn.setFixedHeight(50)
        btn.setStyleSheet("""
            QPushButton {
                font-size: 16px;
                font-weight: bold;
                background-color: #3a3a3a;
                color: white;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #505050;
            }
        """)
        btn.clicked.connect(self.open_new_project)

        btn_layout = QHBoxLayout()
        btn_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_layout.addWidget(btn)

        # 🔥 MUY POCO espacio arriba
        layout.addSpacing(5)

        layout.addWidget(title)
        layout.addSpacing(10)
        layout.addWidget(subtitle)
        layout.addSpacing(15)
        layout.addLayout(btn_layout)

        # 🔥 menos espacio debajo del botón
        layout.addSpacing(5)

        layout.addStretch()

        container.setLayout(layout)
        return container

    # ==============================
    # 🔽 BOTTOM
    # ==============================
    def _build_bottom_section(self):

        container = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)

        box = QFrame()
        box.setStyleSheet("background-color: #1e1e1e; border-radius: 12px;")

        box_layout = QVBoxLayout()
        box_layout.setContentsMargins(10, 20, 10, 10)

        title = QLabel("Proyectos")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: white;")

        self.grid_container = QWidget()
        self.grid_layout = QGridLayout()
        self.grid_layout.setSpacing(20)
        self.grid_container.setLayout(self.grid_layout)

        box_layout.addWidget(title)
        box_layout.addWidget(self.grid_container)

        box.setLayout(box_layout)

        # 🔥 SIN espacio arriba del contenedor
        layout.addWidget(box)
        layout.addStretch()

        container.setLayout(layout)
        return container

    # ==============================
    def showEvent(self, event):
        super().showEvent(event)

        if not self._first_load_done:
            self._first_load_done = True
            return

        self.load_projects()

    # ==============================
    def open_new_project(self):
        screen = NewProjectScreen(self.main_app)
        self.main_app.layout.addWidget(screen)
        self.main_app.layout.setCurrentWidget(screen)

    # ==============================
    def load_projects(self):

        self.projects = get_projects()

        for i in reversed(range(self.grid_layout.count())):
            widget = self.grid_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        self.cards = []

        for p in self.projects:
            project_id = p["id"]
            name = str(p["name"])
            date = p["last_date"].split("T")[0] if p.get("last_date") else "Sin análisis"

            card = self.create_card(project_id, name, date)
            self.cards.append(card)

        self.update_grid()

    # ==============================
    def create_card(self, project_id, name, date):

        card = QFrame()
        card.setMinimumWidth(300)
        card.setMaximumWidth(500)

        card.setStyleSheet("""
            QFrame {
                background-color: #2a2a2a;
                border-radius: 12px;
            }
            QFrame:hover {
                background-color: #323232;
            }
        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(15, 12, 15, 12)

        top = QHBoxLayout()

        title = QLabel(name)
        title.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                color: white;
                background: transparent;
                border: none;
                padding: 0px;
            }
        """)

        btn_edit = QPushButton()
        btn_delete = QPushButton()

        edit_icon = getattr(
            QStyle.StandardPixmap,
            "SP_FileDialogDetailedView",
            QStyle.StandardPixmap.SP_DialogApplyButton
        )
        delete_icon = getattr(
            QStyle.StandardPixmap,
            "SP_TrashIcon",
            QStyle.StandardPixmap.SP_DialogDiscardButton
        )

        btn_edit.setIcon(self.style().standardIcon(edit_icon))
        btn_delete.setIcon(self.style().standardIcon(delete_icon))

        btn_edit.setToolTip("Cambiar nombre")
        btn_delete.setToolTip("Eliminar proyecto")

        btn_edit.setFixedSize(30, 28)
        btn_delete.setFixedSize(30, 28)

        btn_edit.setStyleSheet("""
            QPushButton {
                background-color: #1f4f8f;
                border: 1px solid #3276c8;
                border-radius: 8px;
                padding: 4px;
            }
            QPushButton:hover {
                background-color: #2862ad;
                border-color: #4a8ee0;
            }
        """)

        btn_delete.setStyleSheet("""
            QPushButton {
                background-color: #7a2424;
                border: 1px solid #c33a3a;
                border-radius: 8px;
                padding: 4px;
            }
            QPushButton:hover {
                background-color: #943030;
                border-color: #e04a4a;
            }
        """)

        btn_edit.clicked.connect(lambda: self.edit_project(project_id))
        btn_delete.clicked.connect(lambda: self.delete_project(project_id))

        top.addWidget(title)
        top.addStretch()
        top.addWidget(btn_edit)
        top.addWidget(btn_delete)

        date_label = QLabel(f"Fecha: {date}")
        date_label.setStyleSheet("""
            QLabel {
                color: #bbbbbb;
                font-size: 13px;
                background: transparent;
                border: none;
                padding: 0px;
            }
        """)

        card.mousePressEvent = lambda e: self.open_project(project_id, name)

        layout.addLayout(top)
        layout.addWidget(date_label)

        card.setLayout(layout)
        return card

    # ==============================
    def update_grid(self):

        width = self.width()
        cols = 1 if width < 900 else 2

        for i in reversed(range(self.grid_layout.count())):
            widget = self.grid_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        for i, card in enumerate(self.cards):
            row = i // cols
            col = i % cols
            self.grid_layout.addWidget(card, row, col)

    # ==============================
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_grid()

    # ==============================
    def open_project(self, project_id, name):

        data = get_project_detail(project_id)

        if not data:
            return

        image_path = data.get("image")
        img = load_image(image_path)

        if img is None:
            QMessageBox.critical(
                self,
                "Imagen no disponible",
                "No se pudo cargar la imagen del proyecto. "
                "Verifica que el archivo exista y que la ruta guardada sea valida."
            )
            return

        paneles = data.get("panels", [])

        if not paneles:
            cached_paneles = load_cached_panels(image_path)

            if cached_paneles:
                print(
                    "Backend devolvio 0 paneles; "
                    "usando cache local del analisis."
                )
                paneles = cached_paneles
                self.sync_cached_panels_to_backend(
                    name,
                    image_path,
                    paneles
                )
            else:
                print("Backend devolvio 0 paneles y no hay cache local.")

        paneles = enrich_panels_with_gps(
            image_path,
            paneles
        )

        viewer = MainWindow(
            img,
            paneles,
            self.main_app,
            name,
            image_path
        )

        self.main_app.layout.addWidget(viewer)
        self.main_app.layout.setCurrentWidget(viewer)

    def sync_cached_panels_to_backend(self, name, image_path, paneles):
        try:
            paneles_backend, _paneles_view = build_backend_payloads(paneles)

            if not paneles_backend:
                print("Cache local sin paneles validos para enviar al backend.")
                return

            print(
                f"Reenviando {len(paneles_backend)} paneles del cache "
                "al backend..."
            )
            send_analysis(name, image_path, paneles_backend)

        except Exception as e:
            print("No se pudo sincronizar cache con backend:", e)

    # ==============================
    def edit_project(self, project_id):
        text, ok = QInputDialog.getText(self, "Editar nombre", "Nuevo nombre:")
        if ok and text:
            update_project(project_id, text)
            self.load_projects()

    # ==============================
    def delete_project(self, project_id):
        reply = QMessageBox.question(
            self,
            "Confirmar",
            "¿Eliminar proyecto?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            data = get_project_detail(project_id)
            image_path = data.get("image") if data else None

            delete_project(project_id)

            if image_path:
                if delete_cached_panels(image_path):
                    print("Cache del proyecto eliminado")
                else:
                    print("No habia cache local para ese proyecto")

            self.load_projects()
