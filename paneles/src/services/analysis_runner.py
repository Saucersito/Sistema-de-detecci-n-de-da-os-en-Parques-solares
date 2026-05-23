from src.services.pipeline_service import process_image_pipeline


def run_analysis(image_path, progress_callback=None, cancel_callback=None):

    def update(msg, val):
        if progress_callback:
            progress_callback(msg, val)

    # =========================
    update("Iniciando análisis...", 10)

    img, paneles = process_image_pipeline(
        image_path,
        progress_callback=update,
        cancel_callback=cancel_callback
    )

    update("Finalizando...", 100)

    return paneles
