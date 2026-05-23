from ultralytics import YOLO
import cv2
import numpy as np


class PanelDetector:

    def __init__(self, model_path):
        self.model = YOLO(model_path)

    def detect(self, images, conf, iou):

        is_batch = isinstance(images, list)

        if not isinstance(images, list):
            images = [images]

        results = self.model(
            images,
            conf=conf,
            iou=iou,
            verbose=False
        )

        panels_by_image = []

        for r in results:
            panels = []

            if r.masks is None or r.boxes is None:
                panels_by_image.append(panels)
                continue

            masks = r.masks.xy
            boxes = r.boxes

            for i, mask_polygon in enumerate(masks):

                if len(mask_polygon) < 3:
                    continue

                polygon = np.array(mask_polygon, dtype=np.float32)

                rotated_rect = cv2.minAreaRect(polygon)

                box_points = np.int32(cv2.boxPoints(rotated_rect))

                w_rot = rotated_rect[1][0]
                h_rot = rotated_rect[1][1]
                area = w_rot * h_rot

                x1, y1, x2, y2 = map(int, boxes.xyxy[i].cpu().numpy())

                conf_val = float(boxes.conf[i].cpu().numpy())

                panels.append({
                    'mask_polygon': polygon,
                    'rotated_box': rotated_rect,
                    'box_points': box_points,
                    'xyxy': (x1, y1, x2, y2),
                    'area': area,
                    'confidence': conf_val
                })

            panels_by_image.append(panels)

        if is_batch:
            return panels_by_image

        return panels_by_image[0] if panels_by_image else []
