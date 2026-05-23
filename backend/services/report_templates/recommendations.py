"""
Descripciones técnicas y recomendaciones por tipo de falla.
Las claves coinciden con los status que guarda la BD (modelo Panel.status)
y con DISPLAY_NAMES en paneles/src/config.py.
"""

FAULT_INFO = {
    "Hotspots": {
        "display": "Puntos calientes",
        "description": (
            "Los puntos calientes son zonas con temperatura anormalmente "
            "elevada respecto al resto del módulo. Su origen más frecuente "
            "son microfisuras en celdas, soldaduras defectuosas o fallas en "
            "el diodo de bypass. De no ser corregidos, aceleran la "
            "degradación del módulo y, en casos severos, pueden representar "
            "riesgo de incendio."
        ),
        "recommendations": [
            "Realizar inspección física del módulo, así como de su caja de empalme y conectores.",
            "Ejecutar medición de curva I-V del string asociado para detectar caídas en Isc o Pmax.",
            "Si el hotspot persiste tras la limpieza y revisión eléctrica, considerar el reemplazo del módulo afectado.",
        ],
    },

    "GTA": {
        "display": "Anomalía térmica a tierra",
        "description": (
            "Patrón térmico asociado a una posible falla de aislamiento "
            "entre las partes activas del módulo y tierra. Suele indicar "
            "degradación del encapsulado, presencia de humedad o daños en el "
            "marco o aterrizaje del arreglo."
        ),
        "recommendations": [
            "Verificar el aterrizaje (puesta a tierra) del arreglo y la continuidad de los marcos.",
            "Medir la resistencia de aislamiento de los strings afectados.",
            "Inspeccionar visualmente el módulo en busca de delaminación, humedad o daños en el sello.",
        ],
    },

    "String": {
        "display": "Falla de string",
        "description": (
            "Patrón térmico que evidencia que una cadena (string) de módulos "
            "no está operando correctamente. Las causas típicas son "
            "conectores en mal estado, cableado dañado, fusibles abiertos o "
            "fallas en el inversor u optimizador asociado."
        ),
        "recommendations": [
            "Revisar conectores MC4, cableado DC y fusibles del string.",
            "Verificar el estado del inversor u optimizador asociado al string.",
            "Medir la tensión a circuito abierto (Voc) y la corriente de cortocircuito (Isc) del string.",
        ],
    },

    "suciedad": {
        "display": "Suciedad",
        "description": (
            "Patrón difuso de temperatura más elevada causado por "
            "acumulación de polvo, residuos, excrementos de aves o sombras "
            "parciales sobre el módulo. Aunque no representa una falla "
            "estructural, reduce la generación y, si es persistente, puede "
            "derivar en hotspots localizados."
        ),
        "recommendations": [
            "Programar limpieza con agua desmineralizada y materiales no abrasivos.",
            "Identificar la fuente recurrente de suciedad (vegetación, obra cercana, fauna) y mitigarla.",
            "Repetir la inspección termográfica posterior a la limpieza para validar la recuperación.",
        ],
    },
}


GENERAL_RECOMMENDATIONS_HEADER = (
    "A partir de los hallazgos del análisis, se sugieren las siguientes "
    "acciones generales de mantenimiento. Las recomendaciones específicas por "
    "cada panel afectado se detallan en la sección de registro de daños."
)