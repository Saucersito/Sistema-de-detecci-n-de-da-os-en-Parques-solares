import numpy as np
import cv2


# ==============================
# PARÁMETROS
# ==============================

MIN_PANEL_AREA = 300
MIN_PANEL_SIDE = 12
MEDIAN_AREA_RATIO = 0.35

# Validación de forma: aspect ratio esperado de un panel solar real.
MIN_ASPECT_RATIO = 1.3
MAX_ASPECT_RATIO = 3.0

# Relación entre área de la máscara y área del rotated box.
# Un panel real llena casi todo su rotated box (fill_ratio alto).
MIN_FILL_RATIO = 0.75

# Tolerancia angular (grados) para el filtro global de orientaciones.
ANGLE_CLUSTER_TOLERANCE = 12.0

# Parámetros del clustering + fusión de detecciones duplicadas.
FUSE_IOU_THR = 0.25           # IoU rotado para fusionar directamente
FUSE_CENTER_RATIO = 0.40      # tolerancia de distancia entre centros
                              # como fracción del lado corto
FUSE_ANGLE_TOLERANCE = 15.0   # diferencia angular máxima (mod 180)

# Snap a orientación dominante: después de toda la limpieza, fuerza la
# orientación y dimensiones de cada panel para que respeten la grilla
# global del ortomosaico. Esto corrige las orientaciones erráticas que
# surgen cuando las máscaras de YOLO tienen outliers.
SNAP_ANGLE_TOLERANCE = 20.0   # grados dentro de los cuales un panel se
                              # considera alineado con una orientación dominante
SNAP_PERCENTILE = 3.0         # percentiles para dimensiones robustas


# ==============================
# FILTRAR PANELES PEQUEÑOS
# ==============================

def filter_small_panels(panels):

    filtered = []

    for p in panels:

        w = p['rotated_box'][1][0]
        h = p['rotated_box'][1][1]

        if min(w, h) < MIN_PANEL_SIDE:
            continue

        if p['area'] < MIN_PANEL_AREA:
            continue

        filtered.append(p)

    return filtered


# ==============================
# FILTRO DE FORMA (aspect ratio + fill ratio)
# ==============================

def filter_by_shape(panels):
    """
    Descarta detecciones con:
    - Aspect ratio fuera del rango esperado para paneles solares.
    - Máscara que no llena suficientemente su rotated box.
    """

    filtered = []
    removed_aspect = 0
    removed_fill = 0

    for p in panels:

        w = p['rotated_box'][1][0]
        h = p['rotated_box'][1][1]

        if min(w, h) == 0:
            continue

        aspect = max(w, h) / min(w, h)

        if aspect < MIN_ASPECT_RATIO or aspect > MAX_ASPECT_RATIO:
            removed_aspect += 1
            continue

        polygon = p['mask_polygon']
        mask_area = cv2.contourArea(polygon.astype(np.float32))
        box_area = w * h

        if box_area == 0:
            continue

        fill_ratio = mask_area / box_area

        if fill_ratio < MIN_FILL_RATIO:
            removed_fill += 1
            continue

        filtered.append(p)

    if removed_aspect > 0:
        print(f"  [shape] Eliminados por aspect ratio: {removed_aspect}")
    if removed_fill > 0:
        print(f"  [shape] Eliminados por fill_ratio bajo: {removed_fill}")

    return filtered


# ==============================
# FILTRO ANGULAR GLOBAL
# ==============================

def _normalize_angle(angle):
    """
    Normaliza un ángulo al rango [0, 90). Para filtrado grueso de
    orientaciones globales, módulo 90° es suficiente.
    """
    return angle % 90.0


def _cluster_angles(angles, tolerance):
    """
    Agrupa ángulos en clústers circulares (módulo 90).
    Retorna lista de (centro, conteo) ordenada por conteo descendente.
    """

    if len(angles) == 0:
        return []

    angles_sorted = sorted(angles)
    clusters = []
    current = [angles_sorted[0]]

    for a in angles_sorted[1:]:
        if abs(a - current[-1]) <= tolerance:
            current.append(a)
        else:
            clusters.append(current)
            current = [a]
    clusters.append(current)

    if len(clusters) > 1:
        first_mean = np.mean(clusters[0])
        last_mean = np.mean(clusters[-1])
        circ_dist = min(
            abs(first_mean - last_mean),
            90.0 - abs(first_mean - last_mean)
        )
        if circ_dist <= tolerance:
            merged = clusters[-1] + clusters[0]
            clusters = [merged] + clusters[1:-1]

    centers = [(np.mean(c), len(c)) for c in clusters]
    centers.sort(key=lambda x: x[1], reverse=True)
    return centers


def filter_by_dominant_angles(panels, tolerance=ANGLE_CLUSTER_TOLERANCE,
                               min_cluster_fraction=0.05):
    """
    Elimina paneles cuya orientación no coincide con ninguna orientación
    dominante. Descarta outliers angulares sin tocar paneles alineados
    con la grilla real.
    """

    if len(panels) < 10:
        return panels

    angles = [_normalize_angle(p['rotated_box'][2]) for p in panels]

    clusters = _cluster_angles(angles, tolerance)

    if len(clusters) == 0:
        return panels

    min_count = max(3, int(len(panels) * min_cluster_fraction))
    dominant_centers = [c for c, count in clusters if count >= min_count]

    if len(dominant_centers) == 0:
        return panels

    def _circ_dist(a, b):
        d = abs(a - b) % 90.0
        return min(d, 90.0 - d)

    filtered = []
    for p in panels:
        angle = _normalize_angle(p['rotated_box'][2])
        min_dist = min(_circ_dist(angle, c) for c in dominant_centers)
        if min_dist <= tolerance:
            filtered.append(p)

    removed = len(panels) - len(filtered)
    if removed > 0:
        print(f"  [angles] Orientaciones dominantes: "
              f"{[f'{c:.1f}°' for c in dominant_centers]}, "
              f"eliminados por ángulo: {removed}")

    return filtered


# ==============================
# FILTRAR POR MEDIANA DE ÁREA
# ==============================

def filter_by_median_area(panels, ratio=MEDIAN_AREA_RATIO):

    if len(panels) < 3:
        return panels

    areas = [p['area'] for p in panels]
    median_area = np.median(areas)
    min_area = median_area * ratio

    filtered = [p for p in panels if p['area'] >= min_area]
    removed = len(panels) - len(filtered)

    if removed > 0:
        print(f"  [median] Eliminados por mediana: {removed}")

    return filtered


# ==============================
# IoU ROTADO
# ==============================

def rotated_iou(rect_a, rect_b):

    area_a = rect_a[1][0] * rect_a[1][1]
    area_b = rect_b[1][0] * rect_b[1][1]

    if area_a == 0 or area_b == 0:
        return 0.0

    ret, pts = cv2.rotatedRectangleIntersection(rect_a, rect_b)

    if ret == cv2.INTERSECT_NONE or pts is None:
        return 0.0

    inter = cv2.contourArea(pts)
    union = area_a + area_b - inter

    if union <= 0:
        return 0.0

    return inter / union


# ==============================
# NMS ROTADO CON GRILLA ESPACIAL
# ==============================

def nms_rotated_grid(panels, iou_thr=0.25, cell_size=100):

    if len(panels) == 0:
        return []

    from collections import defaultdict

    order = sorted(range(len(panels)), key=lambda i: panels[i]['area'], reverse=True)

    grid = defaultdict(list)

    def get_cell(cx, cy):
        return (int(cx // cell_size), int(cy // cell_size))

    def get_neighbors(cell):
        cx, cy = cell
        return [(cx + dx, cy + dy) for dx in range(-1, 2) for dy in range(-1, 2)]

    kept = []
    suppressed = set()

    for i in order:
        if i in suppressed:
            continue

        p_i = panels[i]
        cx_i, cy_i = p_i['rotated_box'][0]
        cell_i = get_cell(cx_i, cy_i)

        should_suppress = False

        for neighbor_cell in get_neighbors(cell_i):
            for kept_idx in grid.get(neighbor_cell, []):
                iou_val = rotated_iou(p_i['rotated_box'],
                                      panels[kept_idx]['rotated_box'])
                if iou_val > iou_thr:
                    should_suppress = True
                    break
            if should_suppress:
                break

        if should_suppress:
            suppressed.add(i)
            continue

        kept.append(p_i)
        grid[cell_i].append(i)

    return kept


# ==============================
# CLUSTERING + FUSIÓN DE DUPLICADOS
# ==============================

def _angle_diff_mod180(a, b):
    """Diferencia circular mínima entre dos ángulos (módulo 180°)."""
    d = abs(a - b) % 180.0
    return min(d, 180.0 - d)


def _should_fuse(panel_a, panel_b,
                 iou_thr=FUSE_IOU_THR,
                 center_ratio=FUSE_CENTER_RATIO,
                 angle_tol=FUSE_ANGLE_TOLERANCE):
    """
    Decide si dos detecciones corresponden al mismo panel físico.
    Criterio: IoU rotado alto, O (centros cercanos Y ángulos similares).
    """

    rect_a = panel_a['rotated_box']
    rect_b = panel_b['rotated_box']

    iou = rotated_iou(rect_a, rect_b)
    if iou >= iou_thr:
        return True

    (cxa, cya), (wa, ha), aa = rect_a
    (cxb, cyb), (wb, hb), ab = rect_b

    short_a = min(wa, ha) if min(wa, ha) > 0 else 1.0
    short_b = min(wb, hb) if min(wb, hb) > 0 else 1.0
    short_ref = min(short_a, short_b)

    center_dist = np.hypot(cxa - cxb, cya - cyb)
    if center_dist > short_ref * center_ratio:
        return False

    if _angle_diff_mod180(aa, ab) > angle_tol:
        return False

    return True


def _fuse_cluster(cluster):
    """
    Fusiona varias detecciones del mismo panel en una sola.
    - Centro y tamaño: promedio ponderado por confianza.
    - Ángulo: promedio circular en espacio 2θ (módulo 180°).
    - Polígono y xyxy: los de la detección con mayor confianza.
    - Confianza: la máxima del clúster.
    """

    if len(cluster) == 1:
        return cluster[0]

    confs = np.array([p.get('confidence', 1.0) for p in cluster], dtype=np.float64)
    weights = confs / confs.sum() if confs.sum() > 0 else np.ones_like(confs) / len(confs)

    cx = sum(p['rotated_box'][0][0] * w for p, w in zip(cluster, weights))
    cy = sum(p['rotated_box'][0][1] * w for p, w in zip(cluster, weights))

    widths = []
    heights = []
    angles_2theta = []
    for p in cluster:
        (_, _), (pw, ph), pa = p['rotated_box']
        if pw < ph:
            pw, ph = ph, pw
            pa = pa + 90.0
        widths.append(pw)
        heights.append(ph)
        theta = np.radians(pa * 2.0)
        angles_2theta.append((np.cos(theta), np.sin(theta)))

    w_fused = sum(w * weights[i] for i, w in enumerate(widths))
    h_fused = sum(h * weights[i] for i, h in enumerate(heights))

    cos_sum = sum(c * weights[i] for i, (c, _) in enumerate(angles_2theta))
    sin_sum = sum(s * weights[i] for i, (_, s) in enumerate(angles_2theta))
    angle_fused = np.degrees(np.arctan2(sin_sum, cos_sum)) / 2.0

    fused_rect = ((float(cx), float(cy)),
                  (float(w_fused), float(h_fused)),
                  float(angle_fused))

    best_idx = int(np.argmax(confs))
    best = cluster[best_idx]

    box_points = np.int32(cv2.boxPoints(fused_rect))

    return {
        'mask_polygon': best['mask_polygon'],
        'rotated_box': fused_rect,
        'box_points': box_points,
        'xyxy': best['xyxy'],
        'area': w_fused * h_fused,
        'confidence': float(confs.max()),
    }


def cluster_and_fuse_rotated(panels, cell_size=100):
    """
    Agrupa detecciones que corresponden al mismo panel físico y las
    fusiona en una sola. Maneja:
    - Duplicados obvios (IoU alto)
    - Duplicados desfasados entre tiles (bajo IoU pero centros cercanos)
    """

    if len(panels) == 0:
        return []

    from collections import defaultdict

    grid = defaultdict(list)
    for i, p in enumerate(panels):
        cx, cy = p['rotated_box'][0]
        cell = (int(cx // cell_size), int(cy // cell_size))
        grid[cell].append(i)

    parent = list(range(len(panels)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[rx] = ry

    for i, p_i in enumerate(panels):
        cx_i, cy_i = p_i['rotated_box'][0]
        cell_i = (int(cx_i // cell_size), int(cy_i // cell_size))

        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                neighbor_cell = (cell_i[0] + dx, cell_i[1] + dy)
                for j in grid.get(neighbor_cell, []):
                    if j <= i:
                        continue
                    if _should_fuse(p_i, panels[j]):
                        union(i, j)

    clusters = defaultdict(list)
    for i, p in enumerate(panels):
        clusters[find(i)].append(p)

    fused_panels = [_fuse_cluster(c) for c in clusters.values()]

    n_removed = len(panels) - len(fused_panels)
    if n_removed > 0:
        print(f"  [fuse] Duplicados fusionados: {n_removed} "
              f"(de {len(panels)} a {len(fused_panels)})")

    return fused_panels


# ==============================
# ELIMINAR CONTENIDAS
# ==============================

def remove_contained(panels, threshold=0.7):

    if len(panels) == 0:
        return []

    indexed = list(enumerate(panels))
    indexed.sort(key=lambda x: x[1]['area'], reverse=True)

    kept = []
    suppressed = set()

    for idx, (i, panel_i) in enumerate(indexed):

        if i in suppressed:
            continue

        kept.append(panel_i)

        ax1, ay1, ax2, ay2 = panel_i['xyxy']

        for j, panel_j in indexed[idx+1:]:

            if j in suppressed:
                continue

            bx1, by1, bx2, by2 = panel_j['xyxy']

            area_j = (bx2 - bx1) * (by2 - by1)

            if area_j == 0:
                suppressed.add(j)
                continue

            ix1 = max(ax1, bx1)
            iy1 = max(ay1, by1)
            ix2 = min(ax2, bx2)
            iy2 = min(ay2, by2)

            inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)

            containment = inter / area_j

            if containment > threshold:
                suppressed.add(j)

    return kept


# ==============================
# SNAP A ORIENTACIÓN DOMINANTE
# ==============================

def _long_side_angle_rad(rotated_box):
    """
    Devuelve el ángulo del lado LARGO del rectángulo en radianes,
    en el rango [0, pi). Un panel horizontal y uno "acostado" de
    cabeza dan el mismo ángulo (por la simetría de 180°).
    """
    (_, _), (w, h), a = rotated_box
    if w >= h:
        ang = a
    else:
        ang = a + 90.0
    ang = ang % 180.0
    return np.radians(ang)


def _circular_mean_angle_rad(angles_rad, period=np.pi):
    """
    Media circular de ángulos en un espacio de periodo dado (default pi).
    Usa vectores en 2*angle para evitar que 179° y 1° se cancelen.
    """
    scale = 2 * np.pi / period
    xs = np.cos(np.array(angles_rad) * scale)
    ys = np.sin(np.array(angles_rad) * scale)
    mean_angle_scaled = np.arctan2(np.mean(ys), np.mean(xs))
    return (mean_angle_scaled / scale) % period


def _circular_dist(a, b, period=np.pi):
    """Distancia circular mínima entre dos ángulos (en el mismo periodo)."""
    d = abs(a - b) % period
    return min(d, period - d)


def snap_to_dominant_orientation(panels,
                                   tolerance_deg=SNAP_ANGLE_TOLERANCE,
                                   percentile=SNAP_PERCENTILE):
    """
    Corrige orientaciones erráticas y dimensiones sobredimensionadas
    simultáneamente, usando información GLOBAL de todos los paneles.

    Proceso:
      1. Calcular la orientación dominante global (media circular de los
         ángulos del lado largo).
      2. Calcular las dimensiones medianas globales (lado largo y corto).
      3. Para cada panel:
         a. Si su ángulo está cerca (<tolerance_deg) de la dominante,
            forzarlo EXACTAMENTE a la dominante. Esto elimina el jitter
            de orientación causado por outliers de la máscara.
         b. Proyectar su máscara sobre los ejes de esa orientación
            y calcular dimensiones robustas con percentiles.
         c. Si sus dimensiones quedan muy fuera de la mediana global
            (outlier), limitarlas al rango [0.8*mediana, 1.3*mediana]
            para evitar rectángulos gigantes o minúsculos.

    Esto produce una grilla visualmente uniforme respetando la
    orientación real del ortomosaico.
    """

    if len(panels) < 5:
        return panels

    # --- Paso 1: orientación dominante global ---
    angles_rad = [_long_side_angle_rad(p['rotated_box']) for p in panels]
    dominant_rad = _circular_mean_angle_rad(angles_rad, period=np.pi)
    dominant_deg = np.degrees(dominant_rad) % 180.0

    # --- Paso 2: dimensiones medianas globales ---
    longs = []
    shorts = []
    for p in panels:
        w, h = p['rotated_box'][1]
        longs.append(max(w, h))
        shorts.append(min(w, h))
    median_long = float(np.median(longs))
    median_short = float(np.median(shorts))

    # Ejes del sistema dominante (una sola vez, no por panel)
    axis_long = np.array([np.cos(dominant_rad), np.sin(dominant_rad)],
                          dtype=np.float64)
    axis_short = np.array([-np.sin(dominant_rad), np.cos(dominant_rad)],
                           dtype=np.float64)

    tolerance_rad = np.radians(tolerance_deg)
    p_lo = percentile
    p_hi = 100.0 - percentile

    # Limites suaves para dimensiones (evitan panelones o enanos)
    min_long = median_long * 0.8
    max_long = median_long * 1.3
    min_short = median_short * 0.8
    max_short = median_short * 1.3

    snapped = []
    n_snapped_angle = 0
    n_clamped_size = 0

    for p, ang_rad in zip(panels, angles_rad):

        # ¿Cerca de la orientación dominante?
        dist = _circular_dist(ang_rad, dominant_rad, period=np.pi)

        if dist > tolerance_rad:
            # Panel con orientación anómala: lo dejamos como está
            # (ya fue decidido por filter_by_dominant_angles si pasó hasta acá)
            snapped.append(p)
            continue

        # --- Forzar orientación dominante ---
        n_snapped_angle += 1

        # Proyectar la máscara del panel sobre los ejes dominantes
        pts = p['mask_polygon'].astype(np.float64)
        center = pts.mean(axis=0)
        centered = pts - center
        proj_long = centered @ axis_long
        proj_short = centered @ axis_short

        # Dimensiones robustas por percentiles sobre los ejes dominantes
        long_lo, long_hi = np.percentile(proj_long, [p_lo, p_hi])
        short_lo, short_hi = np.percentile(proj_short, [p_lo, p_hi])

        w_new = float(long_hi - long_lo)
        h_new = float(short_hi - short_lo)

        # Clamp a rango razonable según la mediana global
        w_clamped = float(np.clip(w_new, min_long, max_long))
        h_clamped = float(np.clip(h_new, min_short, max_short))
        if w_clamped != w_new or h_clamped != h_new:
            n_clamped_size += 1
        w_new, h_new = w_clamped, h_clamped

        # Re-centrar usando el centro del rango robusto sobre los ejes
        offset_long = (long_hi + long_lo) / 2.0
        offset_short = (short_hi + short_lo) / 2.0
        cx_new, cy_new = center + offset_long * axis_long + offset_short * axis_short

        new_rect = ((float(cx_new), float(cy_new)),
                    (w_new, h_new),
                    float(dominant_deg))

        # Normalizar a convención de cv2.minAreaRect: angle en (-90, 0]
        while new_rect[2] > 0:
            cx_r, cy_r = new_rect[0]
            wr, hr = new_rect[1]
            new_rect = ((cx_r, cy_r), (hr, wr), new_rect[2] - 90.0)
        while new_rect[2] <= -90:
            cx_r, cy_r = new_rect[0]
            wr, hr = new_rect[1]
            new_rect = ((cx_r, cy_r), (hr, wr), new_rect[2] + 90.0)

        p_new = p.copy()
        p_new['rotated_box'] = new_rect
        p_new['box_points'] = np.int32(cv2.boxPoints(new_rect))
        p_new['area'] = new_rect[1][0] * new_rect[1][1]
        snapped.append(p_new)

    print(f"  [snap] Orientación dominante: {dominant_deg:.1f}° | "
          f"tamaño mediano: {median_long:.0f}x{median_short:.0f}")
    print(f"  [snap] Paneles alineados: {n_snapped_angle}/{len(panels)}, "
          f"clamp de tamaño: {n_clamped_size}")

    return snapped


# ==============================
# PADDING DE TILE DE BORDE
# ==============================

def pad_tile(tile, tile_size):

    real_h, real_w = tile.shape[:2]

    if real_h == tile_size and real_w == tile_size:
        return tile, real_h, real_w

    channels = tile.shape[2] if len(tile.shape) == 3 else 1

    if channels > 1:
        padded = np.zeros((tile_size, tile_size, channels), dtype=tile.dtype)
    else:
        padded = np.zeros((tile_size, tile_size), dtype=tile.dtype)

    padded[:real_h, :real_w] = tile

    return padded, real_h, real_w


# ==============================
# TRASLADAR PANEL A COORDENADAS GLOBALES
# ==============================

def translate_panel(panel, offset_x, offset_y, max_w, max_h):
    """
    Traslada el panel desde coordenadas de tile a coordenadas globales
    del ortomosaico. Preserva el rotated_box robusto original (solo
    traslada su centro) en vez de recalcularlo desde la máscara trasladada,
    para no perder la geometría ajustada.
    """

    p = panel.copy()

    polygon = p['mask_polygon'].copy()
    polygon[:, 0] += offset_x
    polygon[:, 1] += offset_y

    polygon[:, 0] = np.clip(polygon[:, 0], 0, max_w)
    polygon[:, 1] = np.clip(polygon[:, 1], 0, max_h)

    p['mask_polygon'] = polygon

    # Trasladar el rotated_box robusto preservando tamaño y ángulo
    (cx, cy), (w, h), a = panel['rotated_box']
    new_rect = ((cx + offset_x, cy + offset_y), (w, h), a)
    p['rotated_box'] = new_rect
    p['box_points'] = np.int32(cv2.boxPoints(new_rect))
    p['area'] = w * h

    x1, y1, x2, y2 = p['xyxy']
    p['xyxy'] = (
        max(0, x1 + offset_x),
        max(0, y1 + offset_y),
        min(max_w, x2 + offset_x),
        min(max_h, y2 + offset_y)
    )

    return p


# ==============================
# PROCESAMIENTO PRINCIPAL
# ==============================

def process_image(
    img,
    detector,
    tile_size,
    conf,
    iou_threshold,
    overlap=200,
    batch_size=4,
    cancel_callback=None
):

    height, width = img.shape[:2]

    alpha = 0.25
    resultado = (img * alpha).astype(np.uint8)

    paneles = []

    def ensure_not_cancelled():
        if cancel_callback and cancel_callback():
            raise RuntimeError("Analisis cancelado por el usuario")

    def process_batch(batch_tiles, batch_meta):
        if not batch_tiles:
            return

        ensure_not_cancelled()

        detected_batches = detector.detect(
            batch_tiles,
            conf,
            iou_threshold
        )

        for panels, meta in zip(detected_batches, batch_meta):
            x, y, real_h, real_w = meta

            for p in panels:
                cx = p['rotated_box'][0][0]
                cy = p['rotated_box'][0][1]

                if cx >= real_w or cy >= real_h:
                    continue

                p_global = translate_panel(p, x, y, width, height)
                paneles.append(p_global)

    # ==============================
    # IMÁGENES PEQUEÑAS
    # ==============================

    if max(height, width) <= tile_size:

        ensure_not_cancelled()
        panels = detector.detect(img, conf, iou_threshold)
        paneles.extend(panels)

    # ==============================
    # ORTOMOSAICOS GRANDES
    # ==============================

    else:

        step = tile_size - overlap
        batch_tiles = []
        batch_meta = []

        for y in range(0, height, step):
            for x in range(0, width, step):

                ensure_not_cancelled()

                tile = img[y:y+tile_size, x:x+tile_size]
                tile_padded, real_h, real_w = pad_tile(tile, tile_size)

                batch_tiles.append(tile_padded)
                batch_meta.append((x, y, real_h, real_w))

                if len(batch_tiles) >= max(1, int(batch_size)):
                    process_batch(batch_tiles, batch_meta)
                    batch_tiles = []
                    batch_meta = []

        process_batch(batch_tiles, batch_meta)

    # ==============================
    # PIPELINE DE LIMPIEZA
    # ==============================

    print(f"  [tiles] Detecciones crudas: {len(paneles)}")

    paneles = filter_small_panels(paneles)
    print(f"  [filter] Después de filtrar pequeñas: {len(paneles)}")

    paneles = filter_by_shape(paneles)
    print(f"  [shape] Después de filtro de forma: {len(paneles)}")

    paneles = nms_rotated_grid(paneles, iou_thr=0.25, cell_size=100)
    print(f"  [nms_rot] Después de NMS rotado: {len(paneles)}")

    paneles = cluster_and_fuse_rotated(paneles, cell_size=100)
    print(f"  [fuse] Después de fusión: {len(paneles)}")

    paneles = remove_contained(paneles)
    print(f"  [contained] Después de eliminar contenidas: {len(paneles)}")

    paneles = filter_by_median_area(paneles)

    paneles = filter_by_dominant_angles(paneles)

    # Snap final: fuerza la orientación dominante del ortomosaico y
    # recalcula dimensiones usando percentiles. Es el paso definitivo
    # para eliminar orientaciones erráticas y rectángulos sobredimensionados.
    paneles = snap_to_dominant_orientation(paneles)

    print(f"  [final] Paneles finales: {len(paneles)}")

    # ==============================
    # DIBUJAR RESULTADO
    # ==============================

    mask_all = np.zeros((height, width), dtype=np.uint8)

    for p in paneles:

        pts = np.int32(p['mask_polygon'])

        if len(pts) >= 3:
            cv2.fillPoly(mask_all, [pts], 255)

    resultado[mask_all > 0] = img[mask_all > 0]

    return resultado, paneles
