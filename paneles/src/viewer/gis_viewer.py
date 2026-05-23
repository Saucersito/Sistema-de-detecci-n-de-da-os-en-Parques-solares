import os
import cv2
import base64
import tempfile
import numpy as np
import rasterio

from pyproj import Transformer

from PyQt6.QtWebEngineWidgets import (
    QWebEngineView
)


class GISViewer(QWebEngineView):

    def __init__(
        self,
        tiff_path,
        paneles
    ):
        super().__init__()

        self.tiff_path = tiff_path
        self.paneles = paneles

        self.setMinimumWidth(800)
        self.setMinimumHeight(600)

        self.load_map()

    # =====================================
    # LOAD MAP
    # =====================================
    def load_map(self):

        print("=================================")
        print("🔥 CARGANDO GIS")
        print(self.tiff_path)
        print("=================================")

        # =================================
        # LEER TIFF
        # =================================
        with rasterio.open(
            self.tiff_path
        ) as dataset:

            bounds = dataset.bounds

            print("BOUNDS:", bounds)

            print("CRS:", dataset.crs)

            img = dataset.read()

            # =============================
            # RGB
            # =============================
            if img.shape[0] >= 3:

                rgb = np.dstack([
                    img[0],
                    img[1],
                    img[2]
                ])

            else:

                gray = img[0]

                rgb = cv2.cvtColor(
                    gray,
                    cv2.COLOR_GRAY2RGB
                )

            # =================================
            # UTM -> GPS
            # =================================
            transformer = Transformer.from_crs(
                dataset.crs,
                "EPSG:4326",
                always_xy=True
            )

            west, south = transformer.transform(
                bounds.left,
                bounds.bottom
            )

            east, north = transformer.transform(
                bounds.right,
                bounds.top
            )

        # =================================
        # NORMALIZAR
        # =================================
        rgb = cv2.normalize(
            rgb,
            None,
            0,
            255,
            cv2.NORM_MINMAX
        ).astype(np.uint8)

        # =================================
        # PNG TEMP
        # =================================
        temp_png = os.path.join(
            tempfile.gettempdir(),
            "ortho_temp.png"
        )

        cv2.imwrite(
            temp_png,
            cv2.cvtColor(
                rgb,
                cv2.COLOR_RGB2BGR
            )
        )

        # =================================
        # BASE64
        # =================================
        with open(temp_png, "rb") as f:

            img_base64 = base64.b64encode(
                f.read()
            ).decode()

        # =================================
        # DEBUG
        # =================================
        center_lat = (south + north) / 2
        center_lon = (west + east) / 2

        print("=================================")
        print("🔥 GPS FINAL")
        print("WEST:", west)
        print("SOUTH:", south)
        print("EAST:", east)
        print("NORTH:", north)
        print("CENTER:", center_lat, center_lon)
        print("=================================")

        # =================================
        # HTML SIMPLE
        # =================================
        html = f"""
<!DOCTYPE html>
<html>

<head>

<meta charset="utf-8"/>

<style>

html, body {{
    margin: 0;
    width: 100%;
    height: 100%;
    overflow: hidden;
    background: black;
}}

#img {{
    width: 100vw;
    height: 100vh;
    object-fit: contain;
}}

</style>

</head>

<body>

<img
id="img"
src="data:image/png;base64,{img_base64}"
/>

</body>

</html>
"""

        self.setHtml(html)