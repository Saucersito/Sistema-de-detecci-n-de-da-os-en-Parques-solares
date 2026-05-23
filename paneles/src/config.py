MODEL_PATH = "models/best.pt"

TILE_SIZE = 512
TILE_OVERLAP = 200
DETECTION_BATCH_SIZE = 4
CONF_THRESHOLD = 0.7
IOU_MODEL = 0.3

OUTPUT_FOLDER = "resultados"
CACHE_FOLDER = ".cache"
CACHE_VERSION = "analysis-v2"

# =========================
# NOMBRES VISUALES UI
# =========================
DISPLAY_NAMES = {
    "GTA": "Anomalía térmica a tierra",
    "Hotspots": "Puntos calientes",
    "String": "Falla de string",
    "suciedad": "Suciedad",
    "Bueno": "Bueno"
}


def display_name(status):
    return DISPLAY_NAMES.get(status, status)
