import numpy as np
import cv2


def fix_overlaps(paneles, margin=3):

    fixed = []

    for p in paneles:

        if isinstance(p, dict):
            pts = np.array(p["box_points"], dtype=np.int32)
            x, y, w, h = cv2.boundingRect(pts)
            box = [x, y, x + w, y + h]
        else:
            box = list(p[:4])

        for f in fixed:
            fx1, fy1, fx2, fy2 = f

            if not (box[2] < fx1 or box[0] > fx2 or box[3] < fy1 or box[1] > fy2):
                box[1] += margin
                box[3] += margin

        fixed.append(box)

    return fixed


def sort_panels(paneles, row_tolerance=20):

    centers = []

    for p in paneles:
        if isinstance(p, dict) and "box_points" in p:
            pts = np.array(p["box_points"], dtype=np.int32)
            cx = int(np.mean(pts[:, 0]))
            cy = int(np.mean(pts[:, 1]))
        else:
            x1, y1, x2, y2 = p[:4]
            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2

        centers.append((p, cx, cy))

    centers.sort(key=lambda x: x[2])

    rows = []
    current_row = []

    for item in centers:
        if not current_row:
            current_row.append(item)
            continue

        _, _, cy_prev = current_row[-1]
        _, _, cy_curr = item

        if abs(cy_curr - cy_prev) < row_tolerance:
            current_row.append(item)
        else:
            rows.append(current_row)
            current_row = [item]

    if current_row:
        rows.append(current_row)

    sorted_panels = []
    for row in rows:
        row.sort(key=lambda x: x[1])
        sorted_panels.extend([p for p, _, _ in row])

    return sorted_panels
