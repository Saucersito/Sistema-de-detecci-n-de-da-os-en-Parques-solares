import numpy as np
import cv2
import time
import os

from src.image_loader import load_image
from src.services.detection_service import detect_panels
from src.services.classification_service import classify_panel
from src.services.georef_service import enrich_panels_with_gps
from src.services.analysis_cache import load_cached_panels, save_cached_panels
from src.services.panel_sorter import assign_panel_ids


def crop_rotated(img, rect):
    box = cv2.boxPoints(rect)
    box = np.array(box, dtype="float32")

    w = int(rect[1][0])
    h = int(rect[1][1])

    if w < 5 or h < 5:
        return None

    dst_pts = np.array([
        [0, h - 1],
        [0, 0],
        [w - 1, 0],
        [w - 1, h - 1]
    ], dtype="float32")

    M = cv2.getPerspectiveTransform(box, dst_pts)
    warped = cv2.warpPerspective(img, M, (w, h))

    return warped


def process_image_pipeline(image_path, progress_callback=None, cancel_callback=None):

    def update(msg, percent):
        if progress_callback:
            progress_callback(msg, percent)

    def ensure_not_cancelled():
        if cancel_callback and cancel_callback():
            raise RuntimeError("Analisis cancelado por el usuario")

    update("Cargando imagen...", 5)

    img = load_image(image_path)

    if img is None:
        raise Exception("Error cargando la imagen")

    ensure_not_cancelled()

    cached_paneles = load_cached_panels(image_path)

    if cached_paneles is not None:
        update("Usando resultados en cache...", 90)
        cached_paneles = assign_panel_ids(cached_paneles)
        cached_paneles = enrich_panels_with_gps(
            image_path,
            cached_paneles
        )
        save_cached_panels(
            image_path,
            cached_paneles
        )
        update(f"Paneles finales: {len(cached_paneles)}", 95)
        return img, cached_paneles

    update("Detectando paneles...", 25)

    paneles = detect_panels(
        img,
        cancel_callback=cancel_callback
    )

    update(f"{len(paneles)} paneles detectados", 40)

    paneles_finales = []

    update("Clasificando paneles...", 60)

    paneles = assign_panel_ids(paneles)
    total = len(paneles)

    # 🔥 nombre base del proyecto
    project_name = os.path.basename(image_path).split(".")[0]
    project_name = project_name.replace(" ", "_")

    for i, p in enumerate(paneles):
        try:
            ensure_not_cancelled()

            # 🔥 AÑADIR ID (CLAVE PARA SIDEBAR)
            p["id"] = p.get("id", i + 1)

            rect = p.get("rotated_box")

            if rect is None:
                p["status"] = "Bueno"
                paneles_finales.append(p)
                continue

            panel_img = crop_rotated(img, rect)

            if panel_img is None:
                p["status"] = "Bueno"
                paneles_finales.append(p)
                continue

            if panel_img.shape[0] < 10 or panel_img.shape[1] < 10:
                p["status"] = "Bueno"
                paneles_finales.append(p)
                continue

            # =========================
            # 🔥 CLASIFICACIÓN
            # =========================
            status = classify_panel(panel_img)

            valid_classes = ["Bueno", "GTA", "Hotspots", "String", "suciedad"]

            if status not in valid_classes:
                status = "Bueno"

            p["status"] = status
            paneles_finales.append(p)

            # =========================
            # 🔥 GUARDAR EN DATASET (CRUDO)
            # =========================
            if status != "Bueno":

                base_dir = "dataset/paneles"
                carpeta = os.path.join(base_dir, status)
                os.makedirs(carpeta, exist_ok=True)

                timestamp = int(time.time() * 1000)

                nombre = f"{project_name}_{status}_{timestamp}_{i}.jpg"
                ruta = os.path.join(carpeta, nombre)

                cv2.imwrite(ruta, panel_img)

            # progreso
            if total > 0:
                percent = 60 + int((i / total) * 30)
                update(f"Clasificando panel {i+1}/{total}", percent)

        except Exception as e:
            print("Error procesando panel:", e)

            p["status"] = "Bueno"
            paneles_finales.append(p)

    paneles_finales = enrich_panels_with_gps(
        image_path,
        assign_panel_ids(paneles_finales)
    )

    save_cached_panels(
        image_path,
        paneles_finales
    )

    update(f"Paneles finales: {len(paneles_finales)}", 95)

    return img, paneles_finales
