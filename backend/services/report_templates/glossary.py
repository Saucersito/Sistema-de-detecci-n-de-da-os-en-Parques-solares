"""
Glosario de conceptos técnicos del informe.
Texto fijo, basado en el informe de referencia Faraday/Olímpica,
pero adaptado al pipeline real (sin términos específicos de drones/UAV
si no se utilizan, manteniendo los relevantes para el análisis fotovoltaico).
"""

GLOSSARY = [
    ("Termografía",
     "Técnica de inspección no intrusiva que permite medir y visualizar la "
     "temperatura de superficies mediante cámaras termográficas, las cuales "
     "capturan la radiación infrarroja emitida por los objetos. Se utiliza "
     "ampliamente en mantenimiento predictivo y detección de fallas eléctricas "
     "y mecánicas."),

    ("Radiación infrarroja",
     "Energía térmica emitida por un cuerpo en función de su temperatura. "
     "Es la magnitud física que captan las cámaras termográficas."),

    ("Emisividad",
     "Capacidad de un material para emitir radiación infrarroja en comparación "
     "con un cuerpo negro. Parámetro clave para una correcta interpretación de "
     "imágenes térmicas en módulos fotovoltaicos."),

    ("Hotspot (Punto caliente)",
     "Área con temperatura anormalmente elevada en comparación con su entorno. "
     "En módulos fotovoltaicos suele asociarse a microfisuras, soldaduras "
     "defectuosas o problemas en el diodo de bypass."),

    ("Anomalía térmica a tierra (GTA)",
     "Anomalía térmica asociada a una posible falla de aislamiento entre las "
     "partes activas del módulo y tierra. Requiere verificación eléctrica para "
     "confirmar el diagnóstico."),

    ("Falla de string",
     "Patrón térmico que indica que una cadena (string) de módulos no está "
     "operando correctamente. Suele observarse como una línea o conjunto de "
     "módulos con temperatura uniforme distinta a la del arreglo."),

    ("Suciedad",
     "Acumulación de polvo, residuos o sombras parciales sobre el módulo que "
     "reduce la generación. Se identifica como un patrón difuso de temperatura "
     "diferente al resto del panel."),

    ("Microfisura",
     "Fisura interna en una celda fotovoltaica, generalmente no visible a "
     "simple vista, que reduce la eficiencia y puede derivar en hotspots "
     "localizados."),

    ("Diodo de bypass",
     "Componente electrónico interno del módulo que protege a las celdas "
     "frente a sombreado parcial o fallas. Su falla puede producir hotspots o "
     "pérdida de potencia en una sección del módulo."),

    ("YOLO",
     "(You Only Look Once) Familia de modelos de detección de objetos en "
     "tiempo real. En este sistema se utiliza para localizar cada panel "
     "fotovoltaico individual dentro de la imagen."),

    ("EfficientNet",
     "Arquitectura de red neuronal convolucional utilizada para clasificar "
     "cada panel detectado, primero en estado general (Bueno/Malo) y luego en "
     "el tipo específico de falla."),
]
