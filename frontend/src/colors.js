// Colores exactos del visor PyQt (OpenCV BGR convertido a RGB web)
export const STATUS_COLORS = {
  Bueno:    '#00FF00',
  Hotspots: '#FF0000',
  GTA:      '#0000FF',
  String:   '#FFFF00',
  suciedad: '#00FFFF',
  // Categoría adicional (no es un status real del panel, deriva de maintenance_status)
  Mantenimiento: '#FFA500',
}

export const STATUS_LABELS = {
  Bueno:    'Bueno',
  Hotspots: 'Puntos calientes',
  GTA:      'Anomalía térmica a tierra',
  String:   'Falla de string',
  suciedad: 'Suciedad',
  Mantenimiento: 'En mantenimiento',
}
