def prepare_panels(paneles):

    paneles.sort(key=lambda p: p['rotated_box'][0][0])

    columnas = []
    columna_actual = []

    tolerancia = 40

    for panel in paneles:

        cx = panel['rotated_box'][0][0]

        if not columna_actual:
            columna_actual.append(panel)
            continue

        x_actual = columna_actual[0]['rotated_box'][0][0]

        if abs(cx - x_actual) < tolerancia:
            columna_actual.append(panel)
        else:
            columnas.append(columna_actual)
            columna_actual = [panel]

    if columna_actual:
        columnas.append(columna_actual)

    paneles_ordenados = []

    for columna in columnas:

        columna.sort(key=lambda p: p['rotated_box'][0][1])
        paneles_ordenados.extend(columna)

    return paneles_ordenados