import { useMemo } from 'react'
import { MapContainer, TileLayer, Polygon, Popup, useMap } from 'react-leaflet'
import { STATUS_COLORS, STATUS_LABELS } from '../colors'
import 'leaflet/dist/leaflet.css'

function FitBounds({ bounds }) {
  const map = useMap()

  if (bounds && bounds.length > 0) {
    map.fitBounds(bounds, { padding: [30, 30] })
  }

  return null
}

const parseGpsBox = (raw) => {
  if (!raw) return []

  let box = raw

  if (typeof box === 'string') {
    try { box = JSON.parse(box) } catch { return [] }
  }

  if (!Array.isArray(box) || box.length < 4) return []

  const out = []
  for (const point of box) {
    const lat = Number(point?.[0])
    const lon = Number(point?.[1])
    if (Number.isFinite(lat) && Number.isFinite(lon)) {
      out.push([lat, lon])
    }
  }

  return out.length >= 4 ? out : []
}

export default function MapView({ panels, filters, selectedIndex, onPanelClick }) {
  const polygons = useMemo(() => {
    return panels
      .map((p, idx) => {
        if (!filters[p.status]) return null
        const inMaint = p.maintenance_status === 'En mantenimiento'
        if (inMaint && !filters.Mantenimiento) return null
        const box = parseGpsBox(p.gps_box)
        if (box.length < 4) return null
        return { idx, panel: p, box, inMaint }
      })
      .filter(Boolean)
  }, [panels, filters])

  const allPoints = useMemo(
    () => polygons.flatMap(({ box }) => box),
    [polygons]
  )

  const center = useMemo(() => {
    if (allPoints.length === 0) return [0, 0]
    const lat = allPoints.reduce((s, p) => s + p[0], 0) / allPoints.length
    const lon = allPoints.reduce((s, p) => s + p[1], 0) / allPoints.length
    return [lat, lon]
  }, [allPoints])

  if (polygons.length === 0) {
    return (
      <div className="map-empty">
        <p>No hay paneles con georreferencia disponible.</p>
        <p style={{ fontSize: 12, opacity: 0.7 }}>
          Asegúrate de que el ortomosaico fue analizado con un archivo .tiff georreferenciado.
        </p>
      </div>
    )
  }

  return (
    <div className="map-view-container">
      <MapContainer
        center={center}
        zoom={19}
        maxZoom={24}
        scrollWheelZoom
        style={{ width: '100%', height: '100%' }}
      >
        <TileLayer
          attribution='&copy; OpenStreetMap'
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          maxZoom={24}
          maxNativeZoom={19}
        />

        {polygons.map(({ idx, panel, box, inMaint }) => {
          const color = STATUS_COLORS[panel.status] || '#ffffff'
          const isSelected = idx === selectedIndex
          const stroke = isSelected
            ? '#FFD700'
            : (inMaint ? STATUS_COLORS.Mantenimiento : color)
          return (
            <Polygon
              key={idx}
              positions={box}
              pathOptions={{
                color: stroke,
                fillColor: color,
                fillOpacity: 0.35,
                weight: isSelected ? 3 : (inMaint ? 2.5 : 1),
                dashArray: inMaint && !isSelected ? '6 4' : undefined,
              }}
              eventHandlers={{
                click: () => onPanelClick(idx),
              }}
            >
              <Popup>
                <div style={{ fontFamily: 'Inter, sans-serif', fontSize: 13 }}>
                  <h4 style={{ margin: '0 0 6px 0' }}>Panel {panel.id}</h4>
                  <div><b>Estado:</b> {STATUS_LABELS[panel.status] || panel.status}</div>
                  <div><b>Lat:</b> {Number(panel.lat).toFixed(6)}</div>
                  <div><b>Lon:</b> {Number(panel.lon).toFixed(6)}</div>
                  {panel.maintenance_status && (
                    <div><b>Mant.:</b> {panel.maintenance_status}</div>
                  )}
                </div>
              </Popup>
            </Polygon>
          )
        })}

        <FitBounds bounds={allPoints} />
      </MapContainer>
    </div>
  )
}
