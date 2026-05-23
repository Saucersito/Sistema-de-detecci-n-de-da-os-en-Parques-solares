from PyQt6.QtCore import QThread, pyqtSignal

from src.image_loader import load_image
from src.services.analysis_runner import run_analysis
from src.services.api_client import send_analysis
from src.services.panel_payload import build_backend_payloads


class Worker(QThread):
    progress = pyqtSignal(str, int)
    finished = pyqtSignal(object, object)
    failed = pyqtSignal(str)
    cancelled = pyqtSignal()

    def __init__(self, name, image_path):
        super().__init__()
        self.name = name
        self.image_path = image_path
        self._cancel_requested = False

    def request_cancel(self):
        self._cancel_requested = True

    def is_cancelled(self):
        return self._cancel_requested

    def run(self):
        try:
            def update(msg, val):
                if self.is_cancelled():
                    raise RuntimeError("Analisis cancelado por el usuario")
                self.progress.emit(msg, val)

            img = load_image(self.image_path)

            if img is None:
                raise RuntimeError("No se pudo cargar la imagen seleccionada.")

            paneles = run_analysis(
                self.image_path,
                progress_callback=update,
                cancel_callback=self.is_cancelled,
            )

            if self.is_cancelled():
                self.cancelled.emit()
                return

            if paneles is None:
                paneles = []

            paneles_backend, paneles_view = build_backend_payloads(paneles)

            send_analysis(
                self.name,
                self.image_path,
                paneles_backend,
            )

            self.finished.emit(img, paneles_view)

        except RuntimeError as error:
            if "cancelado" in str(error).lower():
                self.cancelled.emit()
            else:
                self.failed.emit(str(error))

        except Exception as error:
            self.failed.emit(str(error))
