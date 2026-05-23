from fastapi import APIRouter
from database import SessionLocal
from models import Project, Analysis, Panel
from datetime import datetime
from sqlalchemy import text
import numpy as np
import json
import io
import os
import cv2
from PIL import Image
from fastapi import HTTPException
from fastapi.responses import StreamingResponse

from services.report_generator import generate_report_pdf

router = APIRouter()


def ensure_panel_geo_columns(db):
    columns = {
        row[1]
        for row in db.execute(text("PRAGMA table_info(panels)")).fetchall()
    }

    if "lat" not in columns:
        db.execute(text("ALTER TABLE panels ADD COLUMN lat FLOAT"))

    if "lon" not in columns:
        db.execute(text("ALTER TABLE panels ADD COLUMN lon FLOAT"))

    if "gps_box" not in columns:
        db.execute(text("ALTER TABLE panels ADD COLUMN gps_box JSON"))

    if "visual_id" not in columns:
        db.execute(text("ALTER TABLE panels ADD COLUMN visual_id INTEGER"))

    if "maintenance_status" not in columns:
        db.execute(text("ALTER TABLE panels ADD COLUMN maintenance_status VARCHAR"))

    if "maintenance_history" not in columns:
        db.execute(text("ALTER TABLE panels ADD COLUMN maintenance_history JSON"))

    db.commit()


def parse_panel_payload(payload):
    if isinstance(payload, dict):
        box_points = payload.get("box_points")
        rotated_box = payload.get("rotated_box")

        if rotated_box:
            (cx, cy), (w, h), _ = rotated_box
            x1 = float(cx) - float(w) / 2
            y1 = float(cy) - float(h) / 2
            x2 = float(cx) + float(w) / 2
            y2 = float(cy) + float(h) / 2
        else:
            x1 = payload.get("x1", 0)
            y1 = payload.get("y1", 0)
            x2 = payload.get("x2", 0)
            y2 = payload.get("y2", 0)

        return (
            x1,
            y1,
            x2,
            y2,
            payload.get("status", "Bueno"),
            box_points,
            payload.get("lat"),
            payload.get("lon"),
            payload.get("gps_box"),
            payload.get("id"),
            payload.get("maintenance_status"),
            payload.get("maintenance_history", []),
        )

    values = list(payload)

    while len(values) < 12:
        values.append(None)

    return tuple(values[:12])


# =========================================
# ROTATED BOX SIN OPENCV
# =========================================
def compute_rotated_box(pts):
    pts = np.array(pts, dtype=np.float32)

    cx = np.mean(pts[:, 0])
    cy = np.mean(pts[:, 1])

    edge1 = pts[1] - pts[0]
    edge2 = pts[2] - pts[1]

    w = np.linalg.norm(edge1)
    h = np.linalg.norm(edge2)

    angle = np.degrees(np.arctan2(edge1[1], edge1[0]))

    return ((float(cx), float(cy)), (float(w), float(h)), float(angle))


# =========================================
# PARSE ROBUSTO DE box_points
# =========================================
def parse_box_points(box_points, x1, y1, x2, y2):

    try:
        pts = box_points

        if isinstance(pts, str):
            pts = json.loads(pts)

            if isinstance(pts, str):
                pts = json.loads(pts)

        if not isinstance(pts, list) or len(pts) < 4:
            raise ValueError("box_points inválido")

        return pts

    except Exception as e:
        print("Error box_points:", box_points, e)

        return [
            [x1, y1],
            [x2, y1],
            [x2, y2],
            [x1, y2]
        ]


# =========================================
# CREAR PROYECTO + ANÁLISIS
# =========================================
@router.post("/project")
def create_project(data: dict):

    db = SessionLocal()
    ensure_panel_geo_columns(db)

    existing = db.execute(
        text("SELECT id FROM projects WHERE name = :name"),
        {"name": data["name"]}
    ).fetchone()

    if existing:
        project_id = existing[0]
    else:
        project = Project(name=data["name"])
        db.add(project)
        db.commit()
        db.refresh(project)
        project_id = project.id

    analysis = Analysis(
        project_id=project_id,
        date=datetime.now().isoformat(),
        image_path=data["image"]
    )

    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    saved_count = 0
    error_count = 0

    for p in data["panels"]:
        try:
            (
                x1,
                y1,
                x2,
                y2,
                status,
                box_points,
                lat,
                lon,
                gps_box,
                visual_id,
                maintenance_status,
                maintenance_history,
            ) = parse_panel_payload(p)

            panel = Panel(
                analysis_id=analysis.id,
                x1=x1,
                y1=y1,
                x2=x2,
                y2=y2,
                status=status,
                visual_id=visual_id,
                maintenance_status=maintenance_status,
                maintenance_history=maintenance_history or [],
                box_points=box_points,
                lat=lat,
                lon=lon,
                gps_box=gps_box
            )

            db.add(panel)
            saved_count += 1

        except Exception as e:
            error_count += 1
            print("Error guardando panel:", e)

    received_count = len(data.get("panels", []))

    if received_count > 0 and saved_count == 0:
        db.execute(
            text("DELETE FROM panels WHERE analysis_id = :id"),
            {"id": analysis.id}
        )
        db.execute(
            text("DELETE FROM analyses WHERE id = :id"),
            {"id": analysis.id}
        )
        db.commit()
        db.close()
        raise HTTPException(
            status_code=500,
            detail=(
                "El backend recibio paneles, pero no pudo guardar ninguno. "
                "Revisa el formato enviado por el frontend."
            )
        )

    db.commit()
    db.close()

    return {
        "status": "ok",
        "panels_received": received_count,
        "panels_saved": saved_count,
        "panel_errors": error_count
    }


# =========================================
# LISTAR PROYECTOS
# =========================================
@router.get("/projects")
def get_projects():

    db = SessionLocal()

    results = db.execute(text("""
        SELECT p.id, p.name, MAX(a.date) as last_date
        FROM projects p
        LEFT JOIN analyses a ON p.id = a.project_id
        GROUP BY p.id, p.name
    """)).fetchall()

    db.close()

    return [
        {"id": r[0], "name": r[1], "last_date": r[2]}
        for r in results
    ]


# =========================================
# DETALLE PROYECTO
# =========================================
@router.get("/project/{project_id}")
def project_detail(project_id: int):

    db = SessionLocal()
    ensure_panel_geo_columns(db)

    project_row = db.execute(
        text("SELECT name FROM projects WHERE id = :id"),
        {"id": project_id}
    ).fetchone()

    project_name = project_row[0] if project_row else None

    analysis = db.execute(text("""
        SELECT a.id, a.image_path
        FROM analyses a
        JOIN panels p ON p.analysis_id = a.id
        WHERE a.project_id = :id
        GROUP BY a.id, a.image_path, a.date
        HAVING COUNT(p.id) > 0
        ORDER BY a.date DESC
        LIMIT 1
    """), {"id": project_id}).fetchone()

    if not analysis:
        db.close()
        return {"image": None, "name": project_name, "panels": []}

    analysis_id, image_path = analysis

    if not image_path:
        db.close()
        return {"image": None, "panels": []}

    panels = db.execute(text("""
        SELECT id, x1, y1, x2, y2, status, box_points, lat, lon, gps_box,
               visual_id, maintenance_status, maintenance_history
        FROM panels
        WHERE analysis_id = :id
        ORDER BY id ASC
    """), {"id": analysis_id}).fetchall()

    paneles_final = []

    for p in panels:

        (
            panel_id,
            x1,
            y1,
            x2,
            y2,
            status,
            box_points,
            lat,
            lon,
            gps_box,
            visual_id,
            maintenance_status,
            maintenance_history,
        ) = p

        try:
            history = maintenance_history or []
            if isinstance(history, str):
                history = json.loads(history)
        except Exception:
            history = []

        visible_id = visual_id or panel_id

        if box_points:

            pts = parse_box_points(box_points, x1, y1, x2, y2)

            rect = compute_rotated_box(pts)

            paneles_final.append({
                "box_points": pts,
                "rotated_box": rect,
                "status": status,
                "id": visible_id,
                "db_id": panel_id,
                "lat": lat,
                "lon": lon,
                "gps_box": gps_box,
                "maintenance_status": maintenance_status,
                "maintenance_history": history,
            })

        else:

            paneles_final.append({
                "box_points": [
                    [x1, y1],
                    [x2, y1],
                    [x2, y2],
                    [x1, y2]
                ],
                "rotated_box": (
                    ((x1 + x2) / 2, (y1 + y2) / 2),
                    (abs(x2 - x1), abs(y2 - y1)),
                    0.0
                ),
                "status": status,
                "id": visible_id,
                "db_id": panel_id,
                "lat": lat,
                "lon": lon,
                "gps_box": gps_box,
                "maintenance_status": maintenance_status,
                "maintenance_history": history,
            })

    db.close()

    # Obtener dimensiones originales de la imagen para el frontend web
    orig_w, orig_h = 0, 0
    try:
        if image_path and os.path.exists(image_path):
            with Image.open(image_path) as im:
                orig_w, orig_h = im.size
    except Exception:
        pass

    return {
        "image": image_path,
        "name": project_name,
        "orig_width": orig_w,
        "orig_height": orig_h,
        "panels": paneles_final
    }


# =========================================
# ACTUALIZAR NOMBRE
# =========================================
@router.put("/project/{project_id}")
def update_project_name(project_id: int, data: dict):

    db = SessionLocal()

    db.execute(
        text("UPDATE projects SET name = :name WHERE id = :id"),
        {"name": data["name"], "id": project_id}
    )

    db.commit()
    db.close()

    return {"status": "ok"}


@router.post("/panel/maintenance")
def update_panel_maintenance(data: dict):
    db = SessionLocal()
    ensure_panel_geo_columns(db)

    project_name = data.get("project_name")
    project_id = data.get("project_id")
    visual_id = data.get("panel_id")
    db_panel_id = data.get("db_id")
    panel_status = data.get("status")
    maintenance_status = data.get("maintenance_status")
    maintenance_history = data.get("maintenance_history", [])

    if (not project_name and project_id is None) or (visual_id is None and db_panel_id is None):
        db.close()
        raise HTTPException(
            status_code=400,
            detail="project_name o project_id, y panel_id o db_id son obligatorios"
        )

    if project_id is not None:
        analysis = db.execute(text("""
            SELECT a.id
            FROM analyses a
            JOIN panels p ON p.analysis_id = a.id
            WHERE a.project_id = :id
            GROUP BY a.id, a.date
            HAVING COUNT(p.id) > 0
            ORDER BY a.date DESC
            LIMIT 1
        """), {"id": int(project_id)}).fetchone()
    else:
        analysis = db.execute(text("""
            SELECT a.id
            FROM analyses a
            JOIN projects pr ON pr.id = a.project_id
            JOIN panels p ON p.analysis_id = a.id
            WHERE pr.name = :name
            GROUP BY a.id, a.date
            HAVING COUNT(p.id) > 0
            ORDER BY a.date DESC
            LIMIT 1
        """), {"name": project_name}).fetchone()

    if not analysis:
        db.close()
        raise HTTPException(status_code=404, detail="Analisis no encontrado")

    analysis_id = analysis[0]

    result = db.execute(text("""
        UPDATE panels
        SET status = COALESCE(:panel_status, status),
            maintenance_status = :maintenance_status,
            maintenance_history = :maintenance_history
        WHERE analysis_id = :analysis_id
          AND (
              (:db_id IS NOT NULL AND id = :db_id)
              OR (:visual_id IS NOT NULL AND COALESCE(visual_id, id) = :visual_id)
          )
    """), {
        "panel_status": panel_status,
        "maintenance_status": maintenance_status,
        "maintenance_history": json.dumps(maintenance_history),
        "analysis_id": analysis_id,
        "visual_id": int(visual_id) if visual_id is not None else None,
        "db_id": int(db_panel_id) if db_panel_id is not None else None,
    })

    db.commit()
    updated = result.rowcount
    db.close()

    if updated == 0:
        raise HTTPException(status_code=404, detail="Panel no encontrado")

    return {"status": "ok", "updated": updated}


# =========================================
# ELIMINAR PROYECTO
# =========================================
@router.delete("/project/{project_id}")
def delete_project(project_id: int):

    db = SessionLocal()

    analyses = db.execute(
        text("SELECT id FROM analyses WHERE project_id = :id"),
        {"id": project_id}
    ).fetchall()

    for a in analyses:
        db.execute(
            text("DELETE FROM panels WHERE analysis_id = :id"),
            {"id": a[0]}
        )

    db.execute(
        text("DELETE FROM analyses WHERE project_id = :id"),
        {"id": project_id}
    )

    db.execute(
        text("DELETE FROM projects WHERE id = :id"),
        {"id": project_id}
    )

    db.commit()
    db.close()

    return {"status": "deleted"}

# =========================================
# DESCARGAR INFORME PDF
# =========================================
@router.get("/project/{project_id}/report")
def download_project_report(project_id: int):

    db = SessionLocal()
    ensure_panel_geo_columns(db)

    # Nombre del proyecto
    project_row = db.execute(
        text("SELECT name FROM projects WHERE id = :id"),
        {"id": project_id}
    ).fetchone()

    if not project_row:
        db.close()
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")

    project_name = project_row[0] or f"proyecto_{project_id}"

    # Analisis mas reciente del proyecto que tenga paneles guardados
    analysis = db.execute(text("""
        SELECT a.id, a.date, a.image_path, COUNT(p.id) AS panel_count
        FROM analyses a
        JOIN panels p ON p.analysis_id = a.id
        WHERE a.project_id = :id
        GROUP BY a.id, a.date, a.image_path
        HAVING COUNT(p.id) > 0
        ORDER BY a.date DESC
        LIMIT 1
    """), {"id": project_id}).fetchone()

    if not analysis:
        db.close()
        raise HTTPException(
            status_code=404,
            detail="El proyecto no tiene paneles guardados en el backend"
        )

    analysis_id, analysis_date, image_path, _panel_count = analysis

    # Paneles del analisis
    panel_rows = db.execute(text("""
        SELECT id, x1, y1, x2, y2, status, lat, lon, gps_box,
               visual_id, maintenance_status, maintenance_history
        FROM panels
        WHERE analysis_id = :id
    """), {"id": analysis_id}).fetchall()

    if not panel_rows:
        db.close()
        raise HTTPException(
            status_code=404,
            detail="El analisis seleccionado no tiene paneles guardados"
        )

    db.close()

    panels = [
        {
            "id": r[0],
            "x1": float(r[1] or 0),
            "y1": float(r[2] or 0),
            "x2": float(r[3] or 0),
            "y2": float(r[4] or 0),
            "status": r[5] or "Bueno",
            "lat": r[6],
            "lon": r[7],
            "gps_box": r[8],
            "visual_id": r[9],
            "maintenance_status": r[10],
            "maintenance_history": r[11],
        }
        for r in panel_rows
    ]

    report_data = {
        "project_name": project_name,
        "analysis_date": analysis_date or "",
        "image_path": image_path,
        "panels": panels,
    }

    try:
        pdf_bytes = generate_report_pdf(report_data)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generando el informe: {e}"
        )

    safe_name = "".join(
        c if c.isalnum() or c in ("-", "_") else "_"
        for c in project_name
    )
    filename = f"informe_{safe_name}.pdf"

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# =========================================
# SERVIR IMAGEN DEL ORTOMOSAICO
# =========================================
@router.get("/project/{project_id}/image")
def get_project_image(project_id: int):

    db = SessionLocal()

    analysis = db.execute(text("""
        SELECT a.image_path
        FROM analyses a
        JOIN panels p ON p.analysis_id = a.id
        WHERE a.project_id = :id
        GROUP BY a.id, a.image_path, a.date
        HAVING COUNT(p.id) > 0
        ORDER BY a.date DESC LIMIT 1
    """), {"id": project_id}).fetchone()

    db.close()

    if not analysis or not analysis[0]:
        raise HTTPException(status_code=404, detail="Imagen no encontrada")

    image_path = analysis[0]

    if not os.path.exists(image_path):
        raise HTTPException(status_code=404, detail="Archivo no encontrado en disco")

    img = Image.open(image_path).convert("RGB")

    max_size = 4000
    if max(img.size) > max_size:
        ratio = max_size / max(img.size)
        img = img.resize(
            (int(img.width * ratio), int(img.height * ratio)),
            Image.LANCZOS
        )

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    buf.seek(0)

    return StreamingResponse(buf, media_type="image/jpeg")


# =========================================
# SERVIR RECORTE DE UN PANEL
# =========================================
@router.get("/project/{project_id}/panel/{panel_index}/crop")
def get_panel_crop(project_id: int, panel_index: int):

    db = SessionLocal()
    ensure_panel_geo_columns(db)

    analysis = db.execute(text("""
        SELECT a.id, a.image_path
        FROM analyses a
        JOIN panels p ON p.analysis_id = a.id
        WHERE a.project_id = :id
        GROUP BY a.id, a.image_path, a.date
        HAVING COUNT(p.id) > 0
        ORDER BY a.date DESC LIMIT 1
    """), {"id": project_id}).fetchone()

    if not analysis:
        db.close()
        raise HTTPException(status_code=404, detail="Analisis no encontrado")

    analysis_id, image_path = analysis

    panels = db.execute(text("""
        SELECT x1, y1, x2, y2, status, box_points
        FROM panels
        WHERE analysis_id = :id
        ORDER BY id ASC
    """), {"id": analysis_id}).fetchall()

    db.close()

    if panel_index < 0 or panel_index >= len(panels):
        raise HTTPException(status_code=404, detail="Panel no encontrado")

    x1, y1, x2, y2, status, box_points_raw = panels[panel_index]

    pts = parse_box_points(box_points_raw, x1, y1, x2, y2)

    if not os.path.exists(image_path):
        raise HTTPException(status_code=404, detail="Imagen no encontrada en disco")

    img = cv2.imread(image_path)

    if img is None:
        pil_img = Image.open(image_path).convert("RGB")
        img = np.array(pil_img)[:, :, ::-1]

    pts_arr = np.array(pts, dtype=np.float32)
    rect = cv2.minAreaRect(pts_arr)
    box = cv2.boxPoints(rect)
    box = np.array(box, dtype=np.float32)

    w = int(rect[1][0])
    h = int(rect[1][1])

    if w < 5 or h < 5:
        raise HTTPException(status_code=400, detail="Panel demasiado pequenno")

    dst_pts = np.array(
        [[0, h - 1], [0, 0], [w - 1, 0], [w - 1, h - 1]],
        dtype=np.float32
    )

    M = cv2.getPerspectiveTransform(box, dst_pts)
    warped = cv2.warpPerspective(img, M, (w, h))

    # Normalizar orientacion: si el recorte sale vertical (alto > ancho)
    # lo rotamos para que siempre se vea horizontal, igual que el visor PyQt
    # (panel_info.py).
    if warped.shape[0] > warped.shape[1]:
        warped = cv2.rotate(warped, cv2.ROTATE_90_CLOCKWISE)

    _, buf = cv2.imencode(".jpg", warped, [cv2.IMWRITE_JPEG_QUALITY, 90])

    return StreamingResponse(io.BytesIO(buf.tobytes()), media_type="image/jpeg")
