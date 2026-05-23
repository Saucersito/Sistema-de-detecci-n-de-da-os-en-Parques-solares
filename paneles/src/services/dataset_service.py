import os
import cv2
import numpy as np


# ==============================
# RECORTE ROTADO (CLAVE)
# ==============================
def crop_rotated(img, pts):

    pts = np.array(pts, dtype="float32")

    rect = cv2.minAreaRect(pts)
    box = cv2.boxPoints(rect)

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

    M = cv2.getPerspectiveTransform(box.astype("float32"), dst_pts)
    warped = cv2.warpPerspective(img, M, (w, h))

    # mantener horizontal
    if warped.shape[0] > warped.shape[1]:
        warped = cv2.rotate(warped, cv2.ROTATE_90_CLOCKWISE)

    return warped


# ==============================
# GUARDAR DATASET (CORREGIDO)
# ==============================
def save_panels_dataset(img, paneles, project_name):

    project_name = project_name.replace(" ", "_")

    # 🔥 RUTA CORRECTA
    base_path = os.path.join("dataset", "paneles", project_name)
    os.makedirs(base_path, exist_ok=True)

    # 🔥 CONTADOR PARA NO SOBREESCRIBIR
    existing = [
        f for f in os.listdir(base_path) if f.endswith(".png")
    ]
    count = len(existing)

    for i, p in enumerate(paneles):

        try:
            if isinstance(p, dict) and "box_points" in p:
                pts = np.array(p["box_points"], dtype=np.float32)
                crop = crop_rotated(img, pts)
            else:
                x1, y1, x2, y2 = map(int, p[:4])
                crop = img[y1:y2, x1:x2]

            if crop is None or crop.size == 0:
                continue

            # 🔥 nombre único
            filename = os.path.join(base_path, f"panel_{count + i}.png")
            cv2.imwrite(filename, crop)

        except Exception as e:
            print("Error guardando panel:", e)