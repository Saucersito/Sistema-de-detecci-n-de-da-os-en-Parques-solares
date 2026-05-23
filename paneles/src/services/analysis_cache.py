import hashlib
import json
import os

import numpy as np

from src.config import (
    CACHE_FOLDER,
    CACHE_VERSION,
    CONF_THRESHOLD,
    DETECTION_BATCH_SIZE,
    IOU_MODEL,
    MODEL_PATH,
    TILE_OVERLAP,
    TILE_SIZE,
)


def _json_safe(value):
    if isinstance(value, np.ndarray):
        return value.tolist()

    if isinstance(value, np.generic):
        return value.item()

    if isinstance(value, tuple):
        return [_json_safe(v) for v in value]

    if isinstance(value, list):
        return [_json_safe(v) for v in value]

    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}

    return value


def _restore_panel(panel):
    if not isinstance(panel, dict):
        return panel

    if panel.get("box_points") is not None:
        panel["box_points"] = np.array(panel["box_points"], dtype=np.float32)

    if panel.get("mask_polygon") is not None:
        panel["mask_polygon"] = np.array(panel["mask_polygon"], dtype=np.float32)

    if panel.get("rotated_box") is not None:
        center, size, angle = panel["rotated_box"]
        panel["rotated_box"] = (
            (float(center[0]), float(center[1])),
            (float(size[0]), float(size[1])),
            float(angle),
        )

    if panel.get("xyxy") is not None:
        panel["xyxy"] = tuple(panel["xyxy"])

    return panel


def _file_signature(path):
    stat = os.stat(path)
    payload = {
        "path": os.path.abspath(path),
        "size": stat.st_size,
        "mtime": int(stat.st_mtime),
        "model": MODEL_PATH,
        "tile_size": TILE_SIZE,
        "tile_overlap": TILE_OVERLAP,
        "batch_size": DETECTION_BATCH_SIZE,
        "conf": CONF_THRESHOLD,
        "iou": IOU_MODEL,
        "version": CACHE_VERSION,
    }
    raw = json.dumps(payload, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def cache_path_for_image(image_path):
    os.makedirs(CACHE_FOLDER, exist_ok=True)
    return os.path.join(CACHE_FOLDER, f"{_file_signature(image_path)}.json")


def load_cached_panels(image_path):
    try:
        cache_path = cache_path_for_image(image_path)

        if not os.path.exists(cache_path):
            return None

        with open(cache_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if data.get("version") != CACHE_VERSION:
            return None

        return [_restore_panel(p) for p in data.get("panels", [])]

    except Exception as e:
        print("No se pudo leer cache:", e)
        return None


def save_cached_panels(image_path, panels):
    try:
        cache_path = cache_path_for_image(image_path)
        payload = {
            "version": CACHE_VERSION,
            "image_path": os.path.abspath(image_path),
            "panels": _json_safe(panels),
        }

        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(payload, f)

    except Exception as e:
        print("No se pudo guardar cache:", e)


def delete_cached_panels(image_path):
    deleted = False

    try:
        cache_path = cache_path_for_image(image_path)

        if os.path.exists(cache_path):
            os.remove(cache_path)
            deleted = True

    except Exception as e:
        print("No se pudo borrar cache exacto:", e)

    try:
        if not os.path.isdir(CACHE_FOLDER):
            return deleted

        target = os.path.abspath(image_path)

        for name in os.listdir(CACHE_FOLDER):
            if not name.lower().endswith(".json"):
                continue

            path = os.path.join(CACHE_FOLDER, name)

            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                if data.get("image_path") == target:
                    os.remove(path)
                    deleted = True

            except Exception:
                continue

    except Exception as e:
        print("No se pudo limpiar cache por imagen:", e)

    return deleted
