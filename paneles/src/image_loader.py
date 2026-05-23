import cv2
import numpy as np
import rasterio


def load_image(path):

    # 🔥 FIX: validar path
    if not path:
        print("⚠ path vacío o None")
        return None

    # 🔥 asegurar string
    path = str(path)

    if path.lower().endswith((".tif", ".tiff")):

        try:
            with rasterio.open(path) as src:
                img = src.read()

            img = np.transpose(img, (1, 2, 0))

            if img.shape[2] > 3:
                img = img[:, :, :3]

            img = img.astype(np.uint8)

        except Exception as e:
            print("❌ Error cargando TIFF:", e)
            return None

    else:
        img = cv2.imread(path)

        if img is None:
            print("❌ No se pudo leer la imagen:", path)
            return None

    return np.ascontiguousarray(img)