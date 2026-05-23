"""
Generador de informe ejecutivo de mantenimiento en PDF.

Uso tipico desde un endpoint FastAPI:

    from backend.services.report_generator import generate_report_pdf

    pdf_bytes = generate_report_pdf(project)   # project: SQLAlchemy Project
    return StreamingResponse(io.BytesIO(pdf_bytes), media_type="application/pdf")

Tambien soporta entrada como dict (ver build_report_data) para pruebas
sin base de datos.
"""

from __future__ import annotations

import io
import os
from collections import Counter
from datetime import datetime
from typing import Any, Iterable

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from services.report_templates.glossary import GLOSSARY
from services.report_templates.methodology import (
    METHODOLOGY_INTRO,
    METHODOLOGY_STEPS,
)
from services.report_templates.recommendations import (
    FAULT_INFO,
    GENERAL_RECOMMENDATIONS_HEADER,
)


# ---------------------------------------------------------------------------
# Configuracion visual
# ---------------------------------------------------------------------------

PRIMARY_COLOR = colors.HexColor("#1F3A93")   # azul corporativo
ACCENT_COLOR = colors.HexColor("#C0392B")    # rojo para alertas
TEXT_GRAY = colors.HexColor("#333333")
LIGHT_GRAY = colors.HexColor("#EFEFEF")

# Mapa de color por estado (consistente con la UI del visualizador)
STATUS_COLORS = {
    "Bueno": colors.HexColor("#27AE60"),
    "Hotspots": colors.HexColor("#E74C3C"),
    "GTA": colors.HexColor("#8E44AD"),
    "String": colors.HexColor("#2980B9"),
    "suciedad": colors.HexColor("#D35400"),
}

# Nombres visuales (espejo de paneles/src/config.py:DISPLAY_NAMES).
# Se mantiene aqui una copia para que el backend no dependa del frontend.
DISPLAY_NAMES = {
    "GTA": "Anomalía térmica a tierra",
    "Hotspots": "Puntos calientes",
    "String": "Falla de string",
    "suciedad": "Suciedad",
    "Bueno": "Bueno",
}

FAULT_ORDER = ["Hotspots", "GTA", "String", "suciedad"]
ALL_STATUS_ORDER = ["Bueno"] + FAULT_ORDER

MAINTENANCE_COLOR = colors.HexColor("#FFA500")


def _parse_history(history: Any) -> list[dict]:
    """maintenance_history puede venir como list o como str JSON."""
    if isinstance(history, list):
        return [h for h in history if isinstance(h, dict)]
    if isinstance(history, str) and history.strip():
        try:
            import json
            parsed = json.loads(history)
            if isinstance(parsed, list):
                return [h for h in parsed if isinstance(h, dict)]
        except Exception:
            return []
    return []


def _maintenance_assigned_date(panel: dict) -> str:
    """Devuelve la fecha del ultimo evento 'Enviado a mantenimiento' del panel.

    Si no se encuentra, intenta el ultimo evento del historial; si no hay
    historial, devuelve 'N/D'.
    """
    history = _parse_history(panel.get("maintenance_history"))
    if not history:
        return "N/D"
    # Busca el evento mas reciente que sea de envio a mantenimiento
    for item in reversed(history):
        action = (item.get("action") or "").lower()
        if "mantenimiento" in action and "marcado" not in action:
            return item.get("date") or "N/D"
    return history[-1].get("date") or "N/D"


CONFIDENTIAL_NOTICE = (
    "DOCUMENTO CONFIDENCIAL - No está permitida la reproducción total o "
    "parcial de este documento por cualquier medio sin permiso expreso del "
    "titular del proyecto."
)


# ---------------------------------------------------------------------------
# Estilos
# ---------------------------------------------------------------------------

def _build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()

    styles = {
        "title": ParagraphStyle(
            "ReportTitle", parent=base["Title"],
            fontName="Helvetica-Bold", fontSize=22, leading=26,
            textColor=PRIMARY_COLOR, alignment=TA_CENTER, spaceAfter=18,
        ),
        "subtitle": ParagraphStyle(
            "ReportSubtitle", parent=base["Normal"],
            fontName="Helvetica", fontSize=13, leading=16,
            textColor=TEXT_GRAY, alignment=TA_CENTER, spaceAfter=8,
        ),
        "h1": ParagraphStyle(
            "H1", parent=base["Heading1"],
            fontName="Helvetica-Bold", fontSize=15, leading=18,
            textColor=PRIMARY_COLOR, spaceBefore=12, spaceAfter=10,
        ),
        "h2": ParagraphStyle(
            "H2", parent=base["Heading2"],
            fontName="Helvetica-Bold", fontSize=12, leading=15,
            textColor=TEXT_GRAY, spaceBefore=8, spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "Body", parent=base["Normal"],
            fontName="Helvetica", fontSize=10, leading=13,
            textColor=TEXT_GRAY, alignment=TA_JUSTIFY, spaceAfter=6,
        ),
        "body_small": ParagraphStyle(
            "BodySmall", parent=base["Normal"],
            fontName="Helvetica", fontSize=9, leading=11,
            textColor=TEXT_GRAY, alignment=TA_JUSTIFY, spaceAfter=4,
        ),
        "caption": ParagraphStyle(
            "Caption", parent=base["Normal"],
            fontName="Helvetica-Oblique", fontSize=8, leading=10,
            textColor=colors.grey, alignment=TA_CENTER, spaceAfter=6,
        ),
        "bullet": ParagraphStyle(
            "Bullet", parent=base["Normal"],
            fontName="Helvetica", fontSize=10, leading=13,
            textColor=TEXT_GRAY, leftIndent=14, bulletIndent=2,
            alignment=TA_JUSTIFY, spaceAfter=3,
        ),
    }
    return styles


# ---------------------------------------------------------------------------
# Encabezado / pie de pagina
# ---------------------------------------------------------------------------

def _draw_page_decorations(canv, doc):
    """Encabezado y pie. Se llama en cada página."""
    canv.saveState()
    width, height = A4

    # Linea superior
    canv.setStrokeColor(PRIMARY_COLOR)
    canv.setLineWidth(1.2)
    canv.line(2 * cm, height - 1.5 * cm, width - 2 * cm, height - 1.5 * cm)

    # Titulo del encabezado (nombre del proyecto, inyectado via doc)
    project_name = getattr(doc, "_project_name", "Informe de mantenimiento")
    canv.setFont("Helvetica-Bold", 9)
    canv.setFillColor(PRIMARY_COLOR)
    canv.drawString(2 * cm, height - 1.2 * cm, project_name.upper())
    canv.setFont("Helvetica", 8)
    canv.setFillColor(TEXT_GRAY)
    canv.drawRightString(
        width - 2 * cm, height - 1.2 * cm,
        "Informe de gestión de mantenimiento",
    )

    # Pie: aviso confidencial + numero de pagina
    canv.setStrokeColor(colors.lightgrey)
    canv.setLineWidth(0.5)
    canv.line(2 * cm, 1.6 * cm, width - 2 * cm, 1.6 * cm)

    canv.setFont("Helvetica-Oblique", 7)
    canv.setFillColor(colors.grey)
    # Aviso (centrado, recortado si es muy largo en una sola linea)
    canv.drawCentredString(width / 2.0, 1.2 * cm, CONFIDENTIAL_NOTICE[:120])
    canv.drawRightString(
        width - 2 * cm, 0.8 * cm,
        f"Pagina {doc.page}",
    )
    canv.restoreState()


# ---------------------------------------------------------------------------
# Adaptador de datos
# ---------------------------------------------------------------------------

def build_report_data(project: Any) -> dict[str, Any]:
    """
    Convierte un objeto Project (SQLAlchemy) o un dict equivalente en una
    estructura plana que las funciones de sección consumen.

    Estructura de salida:
        {
            "project_name": str,
            "analysis_date": str,
            "image_path": str | None,
            "panels": [
                {"id": int, "status": str, "x1": float, "y1": float,
                 "x2": float, "y2": float},
                ...
            ],
        }

    Se toma el ANÁLISIS MÁS RECIENTE del proyecto (por id descendente, ya
    que el campo `date` es String y puede no ser ordenable directamente).
    """
    # Soportar dict para tests
    if isinstance(project, dict):
        return project

    name = getattr(project, "name", None) or "Proyecto sin nombre"

    analyses = list(getattr(project, "analyses", []) or [])
    if not analyses:
        return {
            "project_name": name,
            "analysis_date": "Sin análisis registrado",
            "image_path": None,
            "panels": [],
        }

    # Analisis mas reciente: si los ids son autoincrementales, max(id) sirve
    latest = max(analyses, key=lambda a: getattr(a, "id", 0))

    panels = []
    for p in getattr(latest, "panels", []) or []:
        panels.append({
            "id": getattr(p, "id", None),
            "status": getattr(p, "status", "Bueno") or "Bueno",
            "x1": float(getattr(p, "x1", 0) or 0),
            "y1": float(getattr(p, "y1", 0) or 0),
            "x2": float(getattr(p, "x2", 0) or 0),
            "y2": float(getattr(p, "y2", 0) or 0),
        })

    return {
        "project_name": name,
        "analysis_date": getattr(latest, "date", "") or "",
        "image_path": getattr(latest, "image_path", None),
        "panels": panels,
    }


def _compute_stats(panels: list[dict]) -> dict[str, Any]:
    counter = Counter(p["status"] for p in panels)
    total = len(panels)
    bueno = counter.get("Bueno", 0)
    malos = total - bueno
    by_status = {s: counter.get(s, 0) for s in ALL_STATUS_ORDER}
    pct = {s: (counter.get(s, 0) / total * 100 if total else 0)
           for s in ALL_STATUS_ORDER}
    en_mantenimiento = sum(
        1 for p in panels
        if (p.get("maintenance_status") if isinstance(p, dict) else None)
        == "En mantenimiento"
    )
    return {
        "total": total,
        "bueno": bueno,
        "malos": malos,
        "pct_bueno": (bueno / total * 100) if total else 0,
        "pct_malos": (malos / total * 100) if total else 0,
        "by_status": by_status,
        "pct_by_status": pct,
        "en_mantenimiento": en_mantenimiento,
    }


# ---------------------------------------------------------------------------
# Secciones del informe
# ---------------------------------------------------------------------------

def _section_cover(story: list, data: dict, stats: dict, styles: dict) -> None:
    story.append(Spacer(1, 4 * cm))
    story.append(Paragraph("INFORME DE GESTIÓN DE MANTENIMIENTO", styles["title"]))
    story.append(Paragraph("Sistema fotovoltaico", styles["subtitle"]))
    story.append(Spacer(1, 1.2 * cm))

    story.append(Paragraph(data["project_name"].upper(), styles["title"]))
    story.append(Spacer(1, 1.5 * cm))

    info = [
        ["Fecha de generacion:", datetime.now().strftime("%Y-%m-%d %H:%M")],
        ["Fecha del analisis:", data.get("analysis_date", "") or "N/D"],
        ["Total de paneles analizados:", str(stats["total"])],
        ["Paneles en buen estado:", f"{stats['bueno']} ({stats['pct_bueno']:.1f}%)"],
        ["Paneles con falla:", f"{stats['malos']} ({stats['pct_malos']:.1f}%)"],
        ["Paneles en mantenimiento:", str(stats.get("en_mantenimiento", 0))],
    ]
    t = Table(info, colWidths=[5.5 * cm, 7 * cm])
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Helvetica", 10),
        ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 10),
        ("TEXTCOLOR", (0, 0), (-1, -1), TEXT_GRAY),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -2), 0.3, colors.lightgrey),
    ]))
    story.append(t)

    story.append(PageBreak())


def _section_executive_summary(story, data, stats, styles) -> None:
    story.append(Paragraph("Resumen ejecutivo", styles["h1"]))

    intro = (
        "En el contexto de la energía sostenible, la eficiencia y el "
        "mantenimiento adecuado de los paneles solares fotovoltaicos son "
        "cruciales para garantizar la máxima generación. Este informe "
        "presenta los resultados del análisis automatizado de la planta "
        f"<b>{data['project_name']}</b> mediante un sistema que combina "
        "visión por computadora, inteligencia artificial y aprendizaje "
        "automático para la detección y clasificación de fallas en módulos "
        "fotovoltaicos."
    )
    story.append(Paragraph(intro, styles["body"]))

    summary = (
        f"En el análisis se procesaron en total <b>{stats['total']}</b> "
        f"paneles, de los cuales <b>{stats['bueno']}</b> "
        f"({stats['pct_bueno']:.1f}%) fueron clasificados en buen estado y "
        f"<b>{stats['malos']}</b> ({stats['pct_malos']:.1f}%) presentan "
        "algún tipo de falla. El detalle por tipo de falla se presenta en "
        "las secciones siguientes, junto con las recomendaciones técnicas "
        "asociadas a cada hallazgo."
    )
    story.append(Paragraph(summary, styles["body"]))

    story.append(Paragraph("Características clave del sistema", styles["h2"]))
    bullets = [
        ("<b>Inspección automatizada:</b> elimina inspecciones manuales "
         "costosas mediante procesamiento digital de imágenes."),
        ("<b>Detección de daños:</b> identifica puntos calientes, anomalías "
         "térmicas a tierra, fallas de string y suciedad."),
        ("<b>Trazabilidad:</b> los resultados quedan almacenados en la base "
         "de datos del proyecto para consulta y seguimiento futuro."),
    ]
    for b in bullets:
        story.append(Paragraph(f"&bull;&nbsp;&nbsp;{b}", styles["bullet"]))


def _section_general_info(story, data, stats, styles) -> None:
    story.append(Paragraph("Informacion general del proyecto", styles["h1"]))

    rows = [
        ["Nombre del proyecto", data["project_name"]],
        ["Fecha del análisis", data.get("analysis_date", "") or "N/D"],
        ["Imagen analizada",
         os.path.basename(data["image_path"]) if data.get("image_path") else "N/D"],
        ["Total de paneles detectados", str(stats["total"])],
        ["Paneles con falla detectada", str(stats["malos"])],
    ]
    t = Table(rows, colWidths=[6 * cm, 10 * cm])
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Helvetica", 10),
        ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 10),
        ("BACKGROUND", (0, 0), (0, -1), LIGHT_GRAY),
        ("TEXTCOLOR", (0, 0), (-1, -1), TEXT_GRAY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
    ]))
    story.append(t)


def _section_methodology(story, styles) -> None:
    story.append(Paragraph("Metodología", styles["h1"]))
    story.append(Paragraph(METHODOLOGY_INTRO, styles["body"]))

    rows = [["#", "Etapa", "Descripción"]]
    for i, (name, desc) in enumerate(METHODOLOGY_STEPS, start=1):
        rows.append([
            str(i),
            Paragraph(f"<b>{name}</b>", styles["body_small"]),
            Paragraph(desc, styles["body_small"]),
        ])

    t = Table(rows, colWidths=[1 * cm, 4.5 * cm, 11 * cm], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_COLOR),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 10),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_GRAY]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
    ]))
    story.append(t)


def _section_glossary(story, styles) -> None:
    story.append(Paragraph("Conceptos técnicos", styles["h1"]))
    for term, definition in GLOSSARY:
        story.append(Paragraph(
            f"<b>{term}.</b> {definition}", styles["body"]
        ))


def _section_results_table(story, stats, styles) -> None:
    story.append(Paragraph("Resultados del análisis", styles["h1"]))
    story.append(Paragraph(
        "La siguiente tabla resume la distribución de los paneles según el "
        "estado detectado por el sistema.",
        styles["body"],
    ))

    rows = [["Estado / Tipo de falla", "Cantidad", "% del total"]]
    for status in ALL_STATUS_ORDER:
        rows.append([
            DISPLAY_NAMES.get(status, status),
            str(stats["by_status"][status]),
            f"{stats['pct_by_status'][status]:.1f}%",
        ])
    rows.append([
        "Total",
        str(stats["total"]),
        "100.0%" if stats["total"] else "0.0%",
    ])

    t = Table(rows, colWidths=[8 * cm, 4 * cm, 4 * cm], repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_COLOR),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 10),
        ("FONT", (0, 1), (-1, -1), "Helvetica", 10),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
        # Fila total
        ("BACKGROUND", (0, -1), (-1, -1), LIGHT_GRAY),
        ("FONT", (0, -1), (-1, -1), "Helvetica-Bold", 10),
    ]
    # Pinta una franja de color a la izquierda segun el estado
    for i, status in enumerate(ALL_STATUS_ORDER, start=1):
        color = STATUS_COLORS.get(status, colors.grey)
        style.append(("TEXTCOLOR", (0, i), (0, i), color))
    t.setStyle(TableStyle(style))
    story.append(t)

## esto tambien lo cambie ###


def _section_overview_image(story, data, styles) -> None:
    img_path = data.get("image_path")
    if not img_path or not os.path.isfile(img_path):
        return

    story.append(Paragraph("Visualizacion general", styles["h1"]))
    story.append(Paragraph(
        "Imagen del ortomosaico procesado. Los paneles detectados se "
        "delinean segun su estado en el visualizador de la aplicacion.",
        styles["body"],
    ))

    try:
        # Recomprime la imagen a una resolucion razonable para PDF antes
        # de incrustarla. Esto reduce el tamano del PDF de cientos de MB
        # a unos pocos MB sin perdida visible en el documento impreso.
        from PIL import Image as PILImage

        PILImage.MAX_IMAGE_PIXELS = None

        # Resolucion objetivo: ~150 DPI a 16 cm de ancho = ~945 px
        # Damos margen y usamos 1600 px de ancho maximo.
        MAX_WIDTH = 1600
        JPEG_QUALITY = 80

        with PILImage.open(img_path) as pil_img:
            pil_img = pil_img.convert("RGB")

            if pil_img.width > MAX_WIDTH:
                ratio = MAX_WIDTH / pil_img.width
                new_size = (MAX_WIDTH, int(pil_img.height * ratio))
                pil_img = pil_img.resize(new_size, PILImage.LANCZOS)

            # Guarda la version comprimida en memoria como JPEG
            jpeg_buffer = io.BytesIO()
            pil_img.save(
                jpeg_buffer, format="JPEG",
                quality=JPEG_QUALITY, optimize=True,
            )
            jpeg_buffer.seek(0)

        img = Image(jpeg_buffer, width=16 * cm, height=10 * cm,
                    kind="proportional")
        story.append(img)
        story.append(Paragraph(
            f"Figura. Imagen analizada: {os.path.basename(img_path)}",
            styles["caption"],
        ))
    except Exception as e:
        # Si la imagen no se puede procesar, se omite del informe.
        print(f"No se pudo incluir la imagen del ortomosaico: {e}")
        pass


def _section_damage_registry(story, panels, styles) -> None:
    """
    Registro detallado por tipo de falla.
    No genera una ficha por panel (puede haber cientos); en su lugar,
    para cada tipo de falla detectada agrupa los paneles afectados con sus
    coordenadas y referencia, más la descripción y recomendaciones plantilla.
    """
    story.append(Paragraph("Registro de daños", styles["h1"]))
    story.append(Paragraph(
        "A continuación se detallan los paneles que presentan algún tipo de "
        "falla, agrupados por categoría. Cada panel se identifica con su id "
        "interno y las coordenadas (x, y) del centro de su cuadro "
        "delimitador en píxeles sobre la imagen analizada.",
        styles["body"],
    ))

    grouped: dict[str, list[dict]] = {}
    for p in panels:
        s = p["status"]
        if s == "Bueno":
            continue
        grouped.setdefault(s, []).append(p)

    if not grouped:
        story.append(Paragraph(
            "No se detectaron paneles con falla en este análisis.",
            styles["body"],
        ))
        return

    for status in FAULT_ORDER:
        items = grouped.get(status)
        if not items:
            continue

        info = FAULT_INFO.get(status, {})
        display = info.get("display", DISPLAY_NAMES.get(status, status))

        story.append(Paragraph(
            f"{display} &mdash; {len(items)} paneles afectados",
            styles["h2"],
        ))

        if info.get("description"):
            story.append(Paragraph(info["description"], styles["body"]))

        # Tabla de paneles afectados (limitada a los primeros 30 para no
        # generar PDFs gigantes; el resto se resume)
        max_rows = 30
        rows = [["ID", "Centro X (px)", "Centro Y (px)", "Ancho (px)", "Alto (px)"]]
        for p in items[:max_rows]:
            cx = (p["x1"] + p["x2"]) / 2
            cy = (p["y1"] + p["y2"]) / 2
            w = p["x2"] - p["x1"]
            h = p["y2"] - p["y1"]
            rows.append([
                str(p.get("id", "-")),
                f"{cx:.0f}", f"{cy:.0f}", f"{w:.0f}", f"{h:.0f}",
            ])
        t = Table(rows, colWidths=[2 * cm, 3 * cm, 3 * cm, 3 * cm, 3 * cm],
                  repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), LIGHT_GRAY),
            ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9),
            ("FONT", (0, 1), (-1, -1), "Helvetica", 9),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ]))
        story.append(t)

        if len(items) > max_rows:
            story.append(Paragraph(
                f"<i>Se muestran los primeros {max_rows} paneles de "
                f"{len(items)} con esta falla. El detalle completo puede "
                f"consultarse en el visualizador del proyecto.</i>",
                styles["body_small"],
            ))

        recs = info.get("recommendations", [])
        if recs:
            story.append(Paragraph("Recomendaciones técnicas:", styles["h2"]))
            for r in recs:
                story.append(Paragraph(f"&bull;&nbsp;&nbsp;{r}", styles["bullet"]))

        story.append(Spacer(1, 0.4 * cm))


def _section_maintenance_registry(story, panels, styles) -> None:
    """
    Registro de paneles enviados a mantenimiento.

    Lista todos los paneles cuyo maintenance_status == 'En mantenimiento',
    junto con el tipo de falla original y la fecha en que se asignaron a
    mantenimiento. Limitado a los primeros 30, igual que las otras tablas.
    """
    en_mant = [
        p for p in panels
        if isinstance(p, dict)
        and p.get("maintenance_status") == "En mantenimiento"
    ]

    if not en_mant:
        return

    story.append(Paragraph("Paneles en mantenimiento", styles["h1"]))
    story.append(Paragraph(
        "Listado de paneles que han sido enviados a mantenimiento y aun no "
        "han sido marcados como arreglados. Se incluye la fecha del envio a "
        "mantenimiento y el tipo de falla originalmente detectada.",
        styles["body"],
    ))

    story.append(Paragraph(
        f"<b>{len(en_mant)} paneles</b> actualmente en mantenimiento.",
        styles["body"],
    ))

    max_rows = 30
    rows = [["ID", "Falla original", "Centro X (px)", "Centro Y (px)",
             "Fecha de asignacion"]]
    for p in en_mant[:max_rows]:
        cx = (float(p.get("x1") or 0) + float(p.get("x2") or 0)) / 2
        cy = (float(p.get("y1") or 0) + float(p.get("y2") or 0)) / 2
        falla = DISPLAY_NAMES.get(p.get("status", "Bueno"), p.get("status", "-"))
        fecha = _maintenance_assigned_date(p)
        rows.append([
            str(p.get("id", "-")),
            falla,
            f"{cx:.0f}",
            f"{cy:.0f}",
            fecha,
        ])

    t = Table(
        rows,
        colWidths=[1.6 * cm, 4.4 * cm, 2.6 * cm, 2.6 * cm, 4.8 * cm],
        repeatRows=1,
    )
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), MAINTENANCE_COLOR),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9),
        ("FONT", (0, 1), (-1, -1), "Helvetica", 9),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("ALIGN", (1, 1), (1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_GRAY]),
    ]))
    story.append(t)

    if len(en_mant) > max_rows:
        story.append(Paragraph(
            f"<i>Se muestran los primeros {max_rows} paneles de "
            f"{len(en_mant)} en mantenimiento. El detalle completo puede "
            f"consultarse en el visualizador del proyecto.</i>",
            styles["body_small"],
        ))

    story.append(Spacer(1, 0.4 * cm))


def _section_general_recommendations(story, stats, styles) -> None:
    story.append(Paragraph("Recomendaciones generales", styles["h1"]))
    story.append(Paragraph(GENERAL_RECOMMENDATIONS_HEADER, styles["body"]))

    # Solo se listan las recomendaciones de los tipos de falla efectivamente
    # detectados, para no saturar el informe.
    detected_faults = [
        s for s in FAULT_ORDER if stats["by_status"].get(s, 0) > 0
    ]

    if not detected_faults:
        story.append(Paragraph(
            "No se detectaron fallas relevantes en este análisis. Se "
            "recomienda mantener el plan de inspección periódica.",
            styles["body"],
        ))
        return

    for status in detected_faults:
        info = FAULT_INFO.get(status, {})
        display = info.get("display", DISPLAY_NAMES.get(status, status))
        story.append(Paragraph(display, styles["h2"]))
        for r in info.get("recommendations", []):
            story.append(Paragraph(f"&bull;&nbsp;&nbsp;{r}", styles["bullet"]))


# ---------------------------------------------------------------------------
# Punto de entrada principal
# ---------------------------------------------------------------------------

def generate_report_pdf(project: Any) -> bytes:
    """
    Genera el informe ejecutivo en PDF y devuelve los bytes.

    `project` puede ser:
      - una instancia SQLAlchemy de Project con sus analyses y panels cargados,
      - o un dict con las llaves: project_name, analysis_date, image_path, panels.

    Retorna los bytes del PDF (listos para guardar a disco o enviar por HTTP).
    """
    data = build_report_data(project)
    stats = _compute_stats(data["panels"])
    styles = _build_styles()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2.2 * cm, bottomMargin=2 * cm,
        title=f"Informe de mantenimiento - {data['project_name']}",
        author="Sistema de inspección fotovoltaica",
    )
    # Inyecta el nombre del proyecto para el encabezado de cada pagina
    doc._project_name = data["project_name"]

    story: list = []

    _section_cover(story, data, stats, styles)
    _section_executive_summary(story, data, stats, styles)
    story.append(Spacer(1, 0.4 * cm))
    _section_general_info(story, data, stats, styles)
    story.append(PageBreak())

    _section_methodology(story, styles)
    story.append(PageBreak())

    _section_glossary(story, styles)
    story.append(PageBreak())

    _section_results_table(story, stats, styles)
    story.append(Spacer(1, 0.5 * cm))
    _section_overview_image(story, data, styles)
    story.append(PageBreak())

    _section_damage_registry(story, data["panels"], styles)

    if stats.get("en_mantenimiento", 0) > 0:
        story.append(PageBreak())
        _section_maintenance_registry(story, data["panels"], styles)

    story.append(PageBreak())

    _section_general_recommendations(story, stats, styles)

    doc.build(
        story,
        onFirstPage=_draw_page_decorations,
        onLaterPages=_draw_page_decorations,
    )

    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
