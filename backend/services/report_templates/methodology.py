"""
Texto plantilla de metodología.
Describe el pipeline real del sistema (tiles, YOLO, EfficientNet binario,
EfficientNet multiclase y filtrado).
"""

METHODOLOGY_INTRO = (
    "El sistema realiza un análisis automatizado de imágenes aéreas o "
    "termográficas de plantas solares fotovoltaicas mediante un pipeline de "
    "visión por computadora e inteligencia artificial. El procesamiento se "
    "ejecuta de manera local y los resultados se almacenan en una base de "
    "datos para consulta y seguimiento."
)

METHODOLOGY_STEPS = [
    ("Carga de imagen",
     "El usuario carga la imagen del ortomosaico o registro fotográfico de la "
     "planta a inspeccionar a través de la interfaz de la aplicación."),

    ("División en tiles",
     "La imagen completa se divide en bloques (tiles) de 512x512 píxeles. "
     "Este paso permite procesar imágenes de gran resolución conservando el "
     "detalle de cada panel individual."),

    ("Detección con YOLO",
     "Sobre cada tile se ejecuta un modelo YOLO entrenado para localizar "
     "paneles solares. La detección entrega las coordenadas del cuadro "
     "delimitador (bounding box) y un polígono ajustado a la forma del panel."),

    ("Filtrado de falsos positivos",
     "Las detecciones se filtran según criterios geométricos (forma, área y "
     "ángulo) y se aplica supresión de no máximos (NMS) para evitar "
     "detecciones duplicadas en bordes entre tiles."),

    ("Clasificación binaria",
     "Cada panel detectado se clasifica mediante un modelo EfficientNet-B0 "
     "binario en estado general: Bueno o Malo."),

    ("Clasificación de falla",
     "Los paneles clasificados como Malo se pasan a un segundo modelo "
     "EfficientNet-B0 multiclase que identifica el tipo específico de falla: "
     "Puntos calientes, anomalía térmica a tierra, falla de string o "
     "suciedad."),

    ("Almacenamiento y visualización",
     "Los resultados se persisten en la base de datos asociados al proyecto "
     "correspondiente y se muestran en el visualizador con los paneles "
     "delineados sobre la imagen original, coloreados según su estado."),
]