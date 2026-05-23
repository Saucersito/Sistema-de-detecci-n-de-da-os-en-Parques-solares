def box_points_to_list(box_points):
    if hasattr(box_points, "tolist"):
        return box_points.tolist()
    return box_points


def get_panel_bbox(panel):
    if "rotated_box" in panel and panel["rotated_box"] is not None:
        (cx, cy), (w, h), _ = panel["rotated_box"]
        return (
            int(cx - w / 2),
            int(cy - h / 2),
            int(cx + w / 2),
            int(cy + h / 2),
        )

    if "bbox" in panel and panel["bbox"] is not None:
        x1, y1, x2, y2 = panel["bbox"][:4]
        return int(x1), int(y1), int(x2), int(y2)

    if "box_points" in panel and panel["box_points"] is not None:
        points = box_points_to_list(panel["box_points"])
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        return int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))

    raise ValueError("Panel sin coordenadas validas")


def panel_dict_to_backend_payload(panel):
    x1, y1, x2, y2 = get_panel_bbox(panel)
    return [
        x1,
        y1,
        x2,
        y2,
        panel.get("status", "Bueno"),
        box_points_to_list(panel.get("box_points")),
        panel.get("lat"),
        panel.get("lon"),
        panel.get("gps_box"),
        panel.get("id"),
        panel.get("maintenance_status"),
        panel.get("maintenance_history", []),
    ]


def panel_sequence_to_backend_payload(panel):
    x1, y1, x2, y2, status = panel[:5]
    return [
        int(x1),
        int(y1),
        int(x2),
        int(y2),
        str(status),
        None,
        None,
        None,
        None,
        None,
        None,
        [],
    ]


def build_backend_payloads(paneles):
    paneles_backend = []
    paneles_view = []

    for panel in paneles:
        try:
            if isinstance(panel, dict):
                paneles_view.append(panel)
                paneles_backend.append(panel_dict_to_backend_payload(panel))

            elif isinstance(panel, (list, tuple)) and len(panel) >= 5:
                paneles_view.append(panel)
                paneles_backend.append(panel_sequence_to_backend_payload(panel))

        except Exception as error:
            print("Panel invalido:", error)

    return paneles_backend, paneles_view
