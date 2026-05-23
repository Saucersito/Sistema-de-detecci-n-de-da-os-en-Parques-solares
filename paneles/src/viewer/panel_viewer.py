from PyQt6.QtWidgets import QGraphicsView, QGraphicsScene
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtCore import Qt
import cv2
import numpy as np

from .components.panel_info import PanelInfo


class PanelViewer(QGraphicsView):

    def __init__(self, img, paneles):
        super().__init__()

        self.img_original = img.copy()
        self.paneles = paneles if isinstance(paneles, list) else []

        self.panel_windows = []
        self.selected_idx = -1

        self.scene = QGraphicsScene()
        self.setScene(self.scene)

        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

        self._zoom = 1.0
        self._fitted = False

        self.base_drawn = None

        self.pixmap_item = self.scene.addPixmap(QPixmap())
        self.scene.setSceneRect(self.pixmap_item.boundingRect())

        # 🔥 inicializar visibilidad
        for p in self.paneles:
            if isinstance(p, dict) and "visible" not in p:
                p["visible"] = True

        self.redraw_panels()

    # =========================
    # 🔥 REDRAW COMPLETO
    # =========================
    def redraw_panels(self):
        self.base_drawn = self._draw_panels_opencv()
        self.pixmap_item.setPixmap(self._crear_pixmap(self.base_drawn))
        self.scene.setSceneRect(self.pixmap_item.boundingRect())

    # =========================
    # 🔥 DIBUJO PRINCIPAL
    # =========================
    def _draw_panels_opencv(self):

        base = cv2.convertScaleAbs(self.img_original, alpha=0.4)

        if len(self.img_original.shape) == 3:
            nodata_mask = np.all(self.img_original <= 5, axis=2)
        else:
            nodata_mask = self.img_original <= 5

        base[nodata_mask] = (43, 43, 43)

        overlay = base.copy()

        alpha = 0.25

        for i, p in enumerate(self.paneles):

            # 🔥 FILTRO
            if isinstance(p, dict) and not p.get("visible", True):
                continue

            estado = p.get("status", "Bueno")

            if estado == "Bueno":
                color = (0, 255, 0)
            elif estado == "Hotspots":
                color = (0, 0, 255)
            elif estado == "GTA":
                color = (255, 0, 0)
            elif estado == "String":
                color = (0, 255, 255)
            elif estado == "suciedad":
                color = (255, 255, 0)
            else:
                color = (200, 200, 200)

            if "box_points" in p:
                pts = np.array(p["box_points"], dtype=np.int32)
                cv2.fillPoly(overlay, [pts], color)
                cv2.polylines(base, [pts], True, color, 1)
            else:
                x1, y1, x2, y2 = map(int, p[:4])
                cv2.rectangle(overlay, (x1, y1), (x2, y2), color, -1)
                cv2.rectangle(base, (x1, y1), (x2, y2), color, 1)

        cv2.addWeighted(overlay, alpha, base, 1 - alpha, 0, base)

        return base

    # =========================
    def _crear_pixmap(self, img):
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        return QPixmap.fromImage(
            QImage(rgb.data, w, h, 3 * w, QImage.Format.Format_RGB888)
        )

    # =========================
    # 🔥 REFRESH SOLO SELECCIÓN
    # =========================
    def _refresh_view(self):

        img = self.base_drawn.copy()

        for i, p in enumerate(self.paneles):

            if isinstance(p, dict) and not p.get("visible", True):
                continue

            if i == self.selected_idx:

                if isinstance(p, dict) and "box_points" in p:
                    pts = np.array(p["box_points"], dtype=np.int32)
                    cv2.polylines(img, [pts], True, (0, 255, 255), 2)
                else:
                    x1, y1, x2, y2 = map(int, p[:4])
                    cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 255), 2)

        self.pixmap_item.setPixmap(self._crear_pixmap(img))

    # =========================
    def showEvent(self, event):
        super().showEvent(event)

        if not self._fitted:
            self._fit_image()
            self._fitted = True

    # =========================
    def _fit_image(self):
        self.resetTransform()
        self._zoom = 1.0

        self.fitInView(
            self.scene.sceneRect(),
            Qt.AspectRatioMode.KeepAspectRatio
        )

    # =========================
    def wheelEvent(self, event):

        zoom_in_factor = 1.25
        zoom_out_factor = 1 / zoom_in_factor

        factor = zoom_in_factor if event.angleDelta().y() > 0 else zoom_out_factor

        new_zoom = self._zoom * factor

        if new_zoom < 0.2 or new_zoom > 50:
            return

        self.scale(factor, factor)
        self._zoom = new_zoom

    # =========================
    # 🔥 CLICK SOLO EN VISIBLES
    # =========================
    def mousePressEvent(self, event):

        if event.button() == Qt.MouseButton.LeftButton:

            pos = self.mapToScene(event.pos())
            x_click = int(pos.x())
            y_click = int(pos.y())

            for idx, p in enumerate(self.paneles):

                # 🔥 FILTRO EN CLICK
                if isinstance(p, dict) and not p.get("visible", True):
                    continue

                try:
                    if isinstance(p, dict) and "box_points" in p:

                        pts = np.array(p["box_points"], dtype=np.int32)

                        if cv2.pointPolygonTest(pts, (x_click, y_click), False) >= 0:

                            self.selected_idx = idx
                            self._refresh_view()

                            estado = p.get("status", "OK")
                            self._open_panel(idx, estado)
                            break

                    else:
                        x1, y1, x2, y2 = p[:4]

                        if x1 <= x_click <= x2 and y1 <= y_click <= y2:

                            self.selected_idx = idx
                            self._refresh_view()

                            estado = p[4]
                            self._open_panel(idx, estado)
                            break

                except Exception as e:
                    print("Error click:", e)

        super().mousePressEvent(event)

    # =========================
    # 🔥 FIX AQUÍ (MUY IMPORTANTE)
    # =========================
    def _open_panel(self, idx, estado):

        win = PanelInfo(
            None,
            idx + 1,
            estado,
            self.img_original,
            self.paneles,
            idx,
            viewer=self   # 🔥 CLAVE PARA ACTUALIZAR MAPA
        )

        win.show()
        self.panel_windows.append(win)
