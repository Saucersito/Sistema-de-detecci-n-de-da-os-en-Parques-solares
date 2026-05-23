import rasterio
import numpy as np
import json
from pyproj import Transformer


class GeoReferenceService:

    def __init__(self, tiff_path):
        self.dataset = rasterio.open(tiff_path)
        self.crs = self.dataset.crs
        self.transform = self.dataset.transform

        if self.crs is None:
            raise ValueError("La imagen no tiene CRS/georreferenciacion.")

        self.transformer = Transformer.from_crs(
            self.crs,
            "EPSG:4326",
            always_xy=True
        )

    def close(self):
        try:
            self.dataset.close()
        except Exception:
            pass

    def pixel_to_gps(self, x, y):
        try:
            utm_x, utm_y = self.dataset.xy(int(y), int(x))
            lon, lat = self.transformer.transform(utm_x, utm_y)
            return float(lat), float(lon)
        except Exception as e:
            print("Error pixel_to_gps:", e)
            return None, None

    def panel_center_pixel(self, panel):
        if "box_points" in panel and panel["box_points"] is not None:
            pts = np.array(panel["box_points"], dtype=np.float32)
            x = int(np.mean(pts[:, 0]))
            y = int(np.mean(pts[:, 1]))
            return x, y

        if "rotated_box" in panel and panel["rotated_box"] is not None:
            center = panel["rotated_box"][0]
            return int(center[0]), int(center[1])

        return None, None

    def panel_to_gps(self, panel):
        try:
            x, y = self.panel_center_pixel(panel)

            if x is None or y is None:
                return {"lat": None, "lon": None}

            lat, lon = self.pixel_to_gps(x, y)

            return {
                "lat": lat,
                "lon": lon
            }

        except Exception as e:
            print("Error panel_to_gps:", e)
            return {"lat": None, "lon": None}

    def panel_to_gps_polygon(self, panel):
        try:
            if "box_points" in panel and panel["box_points"] is not None:
                pts = np.array(panel["box_points"], dtype=np.float32)
            elif "rotated_box" in panel and panel["rotated_box"] is not None:
                import cv2
                pts = cv2.boxPoints(panel["rotated_box"])
            else:
                return []

            gps_points = []

            for x, y in pts:
                lat, lon = self.pixel_to_gps(x, y)

                if lat is None or lon is None:
                    continue

                gps_points.append([lat, lon])

            return gps_points

        except Exception as e:
            print("Error panel_to_gps_polygon:", e)
            return []


def enrich_panels_with_gps(tiff_path, paneles):
    if not tiff_path or not str(tiff_path).lower().endswith((".tif", ".tiff")):
        return paneles

    georef = None

    try:
        georef = GeoReferenceService(tiff_path)

        def valid_gps_box(value):
            try:
                if isinstance(value, str):
                    value = json.loads(value)

                if not isinstance(value, list) or len(value) < 4:
                    return False

                lats = []
                lons = []

                for point in value:
                    if not isinstance(point, (list, tuple)) or len(point) < 2:
                        return False
                    lats.append(float(point[0]))
                    lons.append(float(point[1]))

                # Un panel no debe ocupar cientos de metros en el mapa.
                return (
                    max(lats) - min(lats) < 0.001
                    and max(lons) - min(lons) < 0.001
                )

            except Exception:
                return False

        for panel in paneles:
            if not isinstance(panel, dict):
                continue

            if (
                panel.get("lat") is not None
                and panel.get("lon") is not None
                and valid_gps_box(panel.get("gps_box"))
            ):
                continue

            gps = georef.panel_to_gps(panel)
            panel["lat"] = gps.get("lat")
            panel["lon"] = gps.get("lon")
            panel["gps_box"] = georef.panel_to_gps_polygon(panel)

    except Exception as e:
        print("No se pudo georreferenciar paneles:", e)

    finally:
        if georef:
            georef.close()

    return paneles
