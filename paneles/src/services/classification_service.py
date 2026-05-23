import cv2
from src.services.classifier import clasificar_panel


def resize_keep_ratio(img, target_size=224):
    h, w = img.shape[:2]

    if h == 0 or w == 0:
        return img

    if h > w:
        scale = target_size / h
    else:
        scale = target_size / w

    new_w = int(w * scale)
    new_h = int(h * scale)

    return cv2.resize(img, (new_w, new_h))


def classify_panel(panel_img):
    panel_img = resize_keep_ratio(panel_img)
    return clasificar_panel(panel_img)