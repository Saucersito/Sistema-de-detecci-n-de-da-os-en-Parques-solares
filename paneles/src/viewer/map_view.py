from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineSettings
from PyQt6.QtCore import QUrl

import tempfile
import os
import json

from src.services.georef_service import enrich_panels_with_gps


class MapView(QWidget):

    def __init__(self, paneles, image_path=None):
        super().__init__()
        self.image_path = image_path

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)

        self.web = QWebEngineView()

        self.web.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls,
            True
        )

        self.web.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls,
            True
        )

        layout.addWidget(self.web)
        self.setLayout(layout)

        self.create_map(paneles)

    def refresh(self, paneles):
        self.create_map(paneles)

    def _color_for_status(self, status):
        if status == "Bueno":
            return "#00c853"
        if status == "Hotspots":
            return "#ff1744"
        if status == "String":
            return "#ff9100"
        if status == "GTA":
            return "#2979ff"
        if status == "suciedad":
            return "#9e9e9e"
        return "#ffffff"

    def create_map(self, paneles):
        if self.image_path:
            paneles = enrich_panels_with_gps(self.image_path, paneles)

        layers_js = ""
        all_points = []

        for p in paneles:
            if not isinstance(p, dict):
                continue

            if not p.get("visible", True):
                continue

            lat = p.get("lat")
            lon = p.get("lon")
            gps_box = p.get("gps_box") or []
            status = p.get("status", "Bueno")
            panel_id = p.get("id", 0)
            color = self._color_for_status(status)

            if lat is None or lon is None:
                continue

            try:
                lat = float(lat)
                lon = float(lon)
            except Exception:
                continue

            all_points.append([lat, lon])

            popup = f"""
            <h3>Panel {panel_id}</h3>
            <b>Estado:</b> {status}<br>
            <b>Lat:</b> {lat}<br>
            <b>Lon:</b> {lon}
            """

            valid_box = []

            if isinstance(gps_box, str):
                try:
                    gps_box = json.loads(gps_box)
                except Exception:
                    gps_box = []

            if gps_box and len(gps_box) >= 4:
                for point in gps_box:
                    try:
                        valid_box.append([float(point[0]), float(point[1])])
                    except Exception:
                        pass

            if len(valid_box) < 4 and self.image_path:
                p["gps_box"] = []
                p["lat"] = None
                p["lon"] = None
                enrich_panels_with_gps(self.image_path, [p])
                gps_box = p.get("gps_box") or []

                for point in gps_box:
                    try:
                        valid_box.append([float(point[0]), float(point[1])])
                    except Exception:
                        pass

            if len(valid_box) < 4:
                continue

            all_points.extend(valid_box)
            polygon_json = json.dumps(valid_box)

            layers_js += f"""
            L.polygon(
                {polygon_json},
                {{
                    color: '{color}',
                    fillColor: '{color}',
                    fillOpacity: 0.35,
                    weight: 1
                }}
            )
            .addTo(map)
            .bindPopup(`{popup}`);
            """

        if all_points:
            center_lat = sum(p[0] for p in all_points) / len(all_points)
            center_lon = sum(p[1] for p in all_points) / len(all_points)
            bounds_js = f"map.fitBounds({json.dumps(all_points)}, {{padding: [30, 30]}});"
            zoom = 19
        else:
            center_lat = 0
            center_lon = 0
            bounds_js = ""
            zoom = 2

        base_dir = os.path.dirname(os.path.abspath(__file__))

        leaflet_js = os.path.join(
            base_dir,
            "assets",
            "leaflet.js"
        ).replace("\\", "/")

        leaflet_css = os.path.join(
            base_dir,
            "assets",
            "leaflet.css"
        ).replace("\\", "/")

        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8"/>

    <link rel="stylesheet" href="file:///{leaflet_css}" />
    <script src="file:///{leaflet_js}"></script>

    <style>
        html, body {{
            margin: 0;
            padding: 0;
            width: 100%;
            height: 100%;
            background: #111;
        }}

        #map {{
            width: 100%;
            height: 100%;
        }}
    </style>
</head>

<body>
    <div id="map"></div>

    <script>
        var map = L.map('map').setView([{center_lat}, {center_lon}], {zoom});

        L.tileLayer(
            'https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',
            {{
                maxZoom: 24,
                attribution: '&copy; OpenStreetMap'
            }}
        ).addTo(map);

        {layers_js}

        {bounds_js}
    </script>
</body>
</html>
"""

        html_path = os.path.join(
            tempfile.gettempdir(),
            "solar_map.html"
        )

        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html)

        self.web.load(QUrl.fromLocalFile(html_path))
