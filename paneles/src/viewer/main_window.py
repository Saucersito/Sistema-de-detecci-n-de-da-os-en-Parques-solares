from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QMenu,
    QCheckBox,
    QWidgetAction,
    QFileDialog,
    QMessageBox,
    QApplication
)

from PyQt6.QtCore import Qt, QRectF
from src.viewer.map_view import MapView

import numpy as np

from src.viewer.panel_viewer import PanelViewer
from src.viewer.sidebar_metrics import SidebarMetrics
from src.viewer.components.main_layout import MainLayout
from src.ui.sidebar_panel_list import SidebarPanelList

# 🔥 NUEVO
from src.config import display_name
from src.services.api_client import download_project_report
from src.services.analysis_cache import save_cached_panels
from src.services.panel_sorter import assign_panel_ids


class MainWindow(QWidget):

    def __init__(self, img, paneles, main_app=None, project_name="", image_path=None):
        super().__init__()

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.main_app = main_app
        self.project_name = project_name
        self.image_path = image_path
        self.map_view = None
        self.showing_map = False
        self._navigating = False

        if not isinstance(paneles, list):
            paneles = []

        paneles = assign_panel_ids(paneles)

        # =========================
        # 🔥 ID + visible
        # =========================
        for i, p in enumerate(paneles):

            if isinstance(p, dict):

                p["id"] = p.get("id", i + 1)
                p["visible"] = True

        paneles = [
            p for p in paneles
            if isinstance(p, dict)
            or (
                isinstance(p, (list, tuple))
                and len(p) >= 5
            )
        ]

        # =========================
        def get_status(p):

            if isinstance(p, dict):
                return p.get("status", "Bueno")

            return p[4]

        # =========================
        total = len(paneles)

        ok_count = sum(
            1 for p in paneles
            if get_status(p) == "Bueno"
        )

        fail_count = sum(
            1 for p in paneles
            if get_status(p) != "Bueno"
        )

        # =========================
        # 🔥 COMPONENTES
        # =========================
        self.viewer = PanelViewer(img, paneles)
        self.viewer.main_window = self

        self.sidebar = SidebarMetrics(
            total,
            ok_count,
            fail_count,
            paneles
        )

        self.sidebar_panels = SidebarPanelList(
            paneles,
            self.focus_on_panel
        )

        self.ui = MainLayout(
            self.sidebar,
            self.viewer,
            paneles,
            get_status
        )

        # =========================
        # 🔥 LAYOUT PRINCIPAL
        # =========================
        layout = QVBoxLayout()

        layout.setContentsMargins(0, 0, 0, 0)

        layout.addWidget(self.ui)

        self.setLayout(layout)

        # =========================
        # 🔥 SIDEBAR DERECHO
        # =========================
        self.ui.container_layout.insertWidget(
            1,
            self.sidebar_panels
        )

        self.ui.lista.hide()

        # =========================
        # 🔥 FILTRO
        # =========================
        self.filter_menu = QMenu()

        container = QWidget()

        layout_filter = QVBoxLayout()

        layout_filter.setContentsMargins(
            10,
            10,
            10,
            10
        )

        self.checks = {}

        for name in [
            "Bueno",
            "GTA",
            "Hotspots",
            "String",
            "suciedad",
            "En mantenimiento",
        ]:

            # 🔥 NOMBRE VISUAL
            label = (
                "En mantenimiento" if name == "En mantenimiento"
                else display_name(name)
            )
            cb = QCheckBox(label)

            cb.setChecked(True)

            cb.stateChanged.connect(
                self.apply_filter
            )

            layout_filter.addWidget(cb)

            # 🔥 mantener key original
            self.checks[name] = cb

        container.setLayout(layout_filter)

        action = QWidgetAction(self.filter_menu)

        action.setDefaultWidget(container)

        self.filter_menu.addAction(action)

        # =========================
        # 🔥 CONEXIONES
        # =========================
        self.ui.btn_menu.clicked.connect(
            self.toggle_sidebar
        )

        self.ui.btn_home.clicked.connect(
            self.go_home
        )

        self.ui.btn_update.clicked.connect(
            self.update_analysis
        )

        self.ui.btn_filter.clicked.connect(
            self.show_filter_menu
        )
        self.ui.btn_geo.clicked.connect(
            self.toggle_geolocation
        )
        self.ui.btn_report.clicked.connect(
            self.export_report
        )

    # =========================
    # 🔥 SHOW FILTER MENU
    # =========================
    def show_filter_menu(self):

        self.filter_menu.exec(
            self.mapToGlobal(
                self.ui.btn_filter.pos()
            )
        )

    # =========================
    # 🔥 APPLY FILTER
    # =========================
    def apply_filter(self):

        selected = [
            k for k, v in self.checks.items()
            if v.isChecked()
        ]

        maintenance_visible = "En mantenimiento" in selected

        for p in self.viewer.paneles:

            if isinstance(p, dict):

                status_visible = (
                    p.get("status", "Bueno") in selected
                )

                in_maintenance = (
                    p.get("maintenance_status") == "En mantenimiento"
                )

                # Si esta en mantenimiento y se oculta el filtro -> invisible.
                # Si no esta en mantenimiento -> respeta el filtro de status.
                if in_maintenance and not maintenance_visible:
                    p["visible"] = False
                else:
                    p["visible"] = status_visible

        self.viewer.redraw_panels()

        if self.showing_map and self.map_view:
            self.map_view.refresh(self.viewer.paneles)

    # =========================
    # 🔥 FOCUS PANEL
    # =========================
    def focus_on_panel(self, panel):

        try:

            visibles = [
                p for p in self.viewer.paneles
                if isinstance(p, dict) and p.get("visible", True)
            ]

            panel_real = next(
                (p for p in visibles if p is panel),
                None
            )

            if panel_real is None:
                return

            idx = next(
                i for i, p in enumerate(self.viewer.paneles)
                if p is panel_real
            )

            self.viewer.selected_idx = idx

            self.viewer._refresh_view()

            if "box_points" in panel_real:

                pts = np.array(
                    panel_real["box_points"]
                )

                center = pts.mean(axis=0)

                x, y = (
                    int(center[0]),
                    int(center[1])
                )

            else:

                x1, y1, x2, y2 = panel_real[:4]

                x = (x1 + x2) // 2
                y = (y1 + y2) // 2

            self.viewer.centerOn(x, y)

        except Exception as e:

            print(
                "Error navegando panel:",
                e
            )

    # =========================
    # 🔥 TECLADO
    # =========================
    def keyPressEvent(self, event):

        visibles = [
            p for p in self.viewer.paneles
            if isinstance(p, dict) and p.get("visible", True)
        ]

        if not visibles:
            return

        if self.viewer.selected_idx == -1:
            return

        actual = self.viewer.paneles[
            self.viewer.selected_idx
        ]

        if not any(p is actual for p in visibles):
            return

        idx_visible = next(
            i for i, p in enumerate(visibles)
            if p is actual
        )

        # =========================
        if event.key() == Qt.Key.Key_Right:

            idx_visible = (
                idx_visible + 1
            ) % len(visibles)

        elif event.key() == Qt.Key.Key_Left:

            idx_visible = (
                idx_visible - 1
            ) % len(visibles)

        else:
            return

        nuevo_panel = visibles[idx_visible]

        idx_real = next(
            i for i, p in enumerate(self.viewer.paneles)
            if p is nuevo_panel
        )

        self.viewer.selected_idx = idx_real

        self.viewer._refresh_view()

        self.focus_on_panel(nuevo_panel)

    # =========================
    # 🔥 SIDEBAR
    # =========================
    def toggle_sidebar(self):

        self.sidebar.setVisible(
            not self.sidebar.isVisible()
        )

    # =========================
    # 🔥 HOME
    # =========================
    def go_home(self):

        if self.main_app:

            self.main_app.layout.setCurrentIndex(0)

    def save_local_panel_state(self):
        if not self.image_path:
            return

        save_cached_panels(
            self.image_path,
            self.viewer.paneles
        )

    # =========================
    # 🔥 UPDATE
    # =========================
    def update_analysis(self):
        from src.ui.update_project_screen import UpdateProjectScreen

        if not self.main_app:
            QMessageBox.warning(
                self,
                "Sin aplicacion principal",
                "No se puede abrir la pantalla de actualizacion."
            )
            return

        if not self.project_name:
            QMessageBox.warning(
                self,
                "Sin proyecto",
                "No hay un proyecto cargado para actualizar."
            )
            return

        screen = UpdateProjectScreen(
            self.main_app,
            self.project_name,
            previous_screen=self
        )

        self.main_app.layout.addWidget(screen)
        self.main_app.layout.setCurrentWidget(screen)

    # =========================
    # 🔥 EXPORTAR INFORME PDF
    # =========================

    def toggle_geolocation(self):

        if self.showing_map:
            self.ui.set_center_widget(self.viewer)
            self.ui.btn_geo.setText("Geolocalización")
            self.showing_map = False
            return

        paneles = [
            p for p in self.viewer.paneles
            if isinstance(p, dict)
            and p.get("lat") is not None
            and p.get("lon") is not None
        ]

        if not paneles:
            QMessageBox.warning(
                self,
                "Sin geolocalización",
                "No se encontraron coordenadas GPS en los paneles. "
                "Usa una imagen TIFF georreferenciada."
            )
            return

        self.map_view = MapView(self.viewer.paneles, self.image_path)
        self.ui.set_center_widget(self.map_view)
        self.ui.btn_geo.setText("Ver imagen")
        self.showing_map = True

    def export_report(self):

        project_name = self.project_name or ""

        if not project_name:
            QMessageBox.warning(
                self,
                "Sin proyecto",
                "No hay un proyecto cargado para generar el informe."
            )
            return

        safe_name = "".join(
            c if c.isalnum() or c in ("-", "_") else "_"
            for c in project_name
        )
        default_filename = f"informe_{safe_name}.pdf"

        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar informe de mantenimiento",
            default_filename,
            "Documentos PDF (*.pdf)"
        )

        if not save_path:
            return

        if not save_path.lower().endswith(".pdf"):
            save_path += ".pdf"

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)

        try:
            ok, info = download_project_report(
                project_name,
                save_path
            )
        finally:
            QApplication.restoreOverrideCursor()

        if ok:
            QMessageBox.information(
                self,
                "Informe generado",
                f"El informe se guardo correctamente en:\n{info}"
            )
        else:
            QMessageBox.critical(
                self,
                "Error al generar el informe",
                info
            )
