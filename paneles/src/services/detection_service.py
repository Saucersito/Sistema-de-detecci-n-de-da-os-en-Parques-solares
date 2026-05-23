from src.services.tile_processor import process_image
from src.services.detector import PanelDetector
from src.config import (
    CONF_THRESHOLD,
    DETECTION_BATCH_SIZE,
    IOU_MODEL,
    MODEL_PATH,
    TILE_OVERLAP,
    TILE_SIZE,
)

detector = PanelDetector(MODEL_PATH)


# ==============================
# DETECCIÓN ORIGINAL (SIN TOCAR)
# ==============================
def detect_panels(img, cancel_callback=None):

    _, paneles = process_image(
        img,
        detector,
        TILE_SIZE,
        CONF_THRESHOLD,
        IOU_MODEL,
        overlap=TILE_OVERLAP,
        batch_size=DETECTION_BATCH_SIZE,
        cancel_callback=cancel_callback
    )

    return paneles
