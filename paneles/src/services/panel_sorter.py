import numpy as np


def panel_center(panel):
    if isinstance(panel, dict):
        box_points = panel.get("box_points")

        if box_points is not None:
            pts = np.array(box_points, dtype=np.float32)
            if pts.ndim == 2 and pts.shape[0] > 0:
                center = pts.mean(axis=0)
                return float(center[0]), float(center[1])

        rotated_box = panel.get("rotated_box")

        if rotated_box is not None:
            center = rotated_box[0]
            return float(center[0]), float(center[1])

        xyxy = panel.get("xyxy")

        if xyxy is not None and len(xyxy) >= 4:
            x1, y1, x2, y2 = xyxy[:4]
            return (float(x1) + float(x2)) / 2, (float(y1) + float(y2)) / 2

        return 0.0, 0.0

    if isinstance(panel, (list, tuple)) and len(panel) >= 4:
        x1, y1, x2, y2 = panel[:4]
        return (float(x1) + float(x2)) / 2, (float(y1) + float(y2)) / 2

    return 0.0, 0.0


def panel_height(panel):
    if isinstance(panel, dict):
        box_points = panel.get("box_points")

        if box_points is not None:
            pts = np.array(box_points, dtype=np.float32)
            if pts.ndim == 2 and pts.shape[0] >= 2:
                return float(np.ptp(pts[:, 1]))

        rotated_box = panel.get("rotated_box")

        if rotated_box is not None:
            size = rotated_box[1]
            return float(min(size[0], size[1]))

        xyxy = panel.get("xyxy")

        if xyxy is not None and len(xyxy) >= 4:
            return abs(float(xyxy[3]) - float(xyxy[1]))

    if isinstance(panel, (list, tuple)) and len(panel) >= 4:
        return abs(float(panel[3]) - float(panel[1]))

    return 20.0


def sort_panels_spatial(paneles):
    if not paneles:
        return []

    items = []

    for panel in paneles:
        x, y = panel_center(panel)
        h = panel_height(panel)
        items.append({
            "panel": panel,
            "x": x,
            "y": y,
            "h": max(1.0, h)
        })

    median_h = float(np.median([item["h"] for item in items]))
    row_tolerance = max(12.0, median_h * 1.8)

    items.sort(key=lambda item: (item["y"], item["x"]))

    rows = []

    for item in items:
        placed = False

        for row in rows:
            if abs(item["y"] - row["y"]) <= row_tolerance:
                row["items"].append(item)
                row["y"] = float(np.mean([i["y"] for i in row["items"]]))
                placed = True
                break

        if not placed:
            rows.append({
                "y": item["y"],
                "items": [item]
            })

    rows.sort(key=lambda row: row["y"])

    sorted_panels = []

    for row in rows:
        row["items"].sort(key=lambda item: item["x"])
        sorted_panels.extend(item["panel"] for item in row["items"])

    return sorted_panels


def assign_panel_ids(paneles):
    sorted_paneles = sort_panels_spatial(paneles)

    for i, panel in enumerate(sorted_paneles, start=1):
        if isinstance(panel, dict):
            panel["id"] = i

    return sorted_paneles


def sort_panels(paneles, mode="rows"):
    if mode == "rows":
        return sort_panels_spatial(paneles)

    if mode == "cols":
        return sorted(paneles, key=lambda p: panel_center(p))

    return paneles
