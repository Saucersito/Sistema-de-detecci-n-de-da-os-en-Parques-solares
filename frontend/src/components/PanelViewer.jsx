import { useRef, useEffect, useState } from 'react'
import { STATUS_COLORS } from '../colors'

export default function PanelViewer({ imageUrl, panels, filters, selectedIndex, onPanelClick, origSize }) {
  const containerRef = useRef()
  const wrapperRef = useRef()
  const imgRef = useRef()

  // Zoom y pan con refs — sin re-render en cada movimiento
  const zoomRef = useRef(1)
  const panRef = useRef({ x: 0, y: 0 })
  const dragging = useRef(false)
  const lastPos = useRef({ x: 0, y: 0 })
  const dragMoved = useRef(false)

  // Para re-renderizar el SVG cuando cambian paneles, filtros o selección
  const [imgSize, setImgSize] = useState({ w: 0, h: 0 })
  const [tick, setTick] = useState(0)

  // Aplica el transform directamente al DOM — instantáneo, sin React
  const applyTransform = () => {
    if (!wrapperRef.current) return
    const { x, y } = panRef.current
    const z = zoomRef.current
    wrapperRef.current.style.transform = `translate(${x}px, ${y}px) scale(${z})`
  }

  // Ajusta la imagen para que entre completa en el contenedor
  const fitImage = () => {
    if (!containerRef.current || !imgRef.current) return
    const { clientWidth, clientHeight } = containerRef.current
    const { naturalWidth, naturalHeight } = imgRef.current
    if (!naturalWidth || !naturalHeight) return

    const scale = Math.min(clientWidth / naturalWidth, clientHeight / naturalHeight) * 0.97
    zoomRef.current = scale
    panRef.current = {
      x: (clientWidth - naturalWidth * scale) / 2,
      y: (clientHeight - naturalHeight * scale) / 2,
    }
    setImgSize({ w: naturalWidth, h: naturalHeight })
    applyTransform()
  }

  // Zoom con rueda del mouse — rápido, sin state
  useEffect(() => {
    const el = containerRef.current
    if (!el) return

    const handleWheel = (e) => {
      e.preventDefault()
      const factor = e.deltaY > 0 ? 0.85 : 1.15
      const newZoom = Math.min(Math.max(zoomRef.current * factor, 0.03), 30)

      const rect = el.getBoundingClientRect()
      const mx = e.clientX - rect.left
      const my = e.clientY - rect.top

      panRef.current = {
        x: mx - (mx - panRef.current.x) * (newZoom / zoomRef.current),
        y: my - (my - panRef.current.y) * (newZoom / zoomRef.current),
      }
      zoomRef.current = newZoom
      applyTransform()
    }

    el.addEventListener('wheel', handleWheel, { passive: false })
    return () => el.removeEventListener('wheel', handleWheel)
  }, [])

  // Re-dibujar SVG cuando cambia selección, paneles o filtros
  useEffect(() => {
    setTick(t => t + 1)
  }, [selectedIndex, panels, filters])

  const handleMouseDown = (e) => {
    if (e.button !== 0) return
    dragging.current = true
    dragMoved.current = false
    lastPos.current = { x: e.clientX, y: e.clientY }
  }

  const handleMouseMove = (e) => {
    if (!dragging.current) return
    const dx = e.clientX - lastPos.current.x
    const dy = e.clientY - lastPos.current.y
    if (Math.abs(dx) > 2 || Math.abs(dy) > 2) dragMoved.current = true
    panRef.current = {
      x: panRef.current.x + dx,
      y: panRef.current.y + dy,
    }
    lastPos.current = { x: e.clientX, y: e.clientY }
    applyTransform()
  }

  const handleMouseUp = () => { dragging.current = false }

  return (
    <div
      ref={containerRef}
      className="panel-viewer-container"
      onMouseDown={handleMouseDown}
      onMouseMove={handleMouseMove}
      onMouseUp={handleMouseUp}
      onMouseLeave={handleMouseUp}
      style={{ cursor: 'grab' }}
    >
      <div
        ref={wrapperRef}
        style={{
          position: 'absolute',
          transformOrigin: '0 0',
          transform: 'translate(0px, 0px) scale(1)',
        }}
      >
        {/* Imagen del ortomosaico */}
        <img
          ref={imgRef}
          src={imageUrl}
          onLoad={fitImage}
          style={{ display: 'block', opacity: 0.45, userSelect: 'none' }}
          draggable={false}
          alt="Ortomosaico"
        />

        {/* Overlay SVG con paneles coloreados */}
        {imgSize.w > 0 && (
          <svg
            style={{
              position: 'absolute',
              top: 0,
              left: 0,
              width: imgSize.w,
              height: imgSize.h,
            }}
            viewBox={`0 0 ${origSize?.w || imgSize.w} ${origSize?.h || imgSize.h}`}
          >
            {panels.map((panel, idx) => {
              if (!filters[panel.status]) return null
              const inMaint = panel.maintenance_status === 'En mantenimiento'
              if (inMaint && !filters.Mantenimiento) return null
              const pts = panel.box_points
              if (!pts || pts.length < 3) return null

              const color = STATUS_COLORS[panel.status] || '#ffffff'
              const points = pts.map(p => `${p[0]},${p[1]}`).join(' ')
              const isSelected = idx === selectedIndex
              const strokeColor = isSelected
                ? '#FFD700'
                : (inMaint ? STATUS_COLORS.Mantenimiento : color)

              return (
                <g key={idx}>
                  <polygon
                    points={points}
                    fill={color + '66'}
                    stroke={strokeColor}
                    strokeWidth={isSelected ? 10 : 4}
                    strokeDasharray={inMaint && !isSelected ? '8 6' : undefined}
                    onClick={(e) => {
                      e.stopPropagation()
                      if (!dragMoved.current) onPanelClick(idx)
                    }}
                    style={{ cursor: 'pointer' }}
                  />
                </g>
              )
            })}
          </svg>
        )}
      </div>
    </div>
  )
}
