import { useRef, useState } from 'react'
import { PieChart, Pie, Cell, Tooltip } from 'recharts'
import { STATUS_COLORS, STATUS_LABELS } from '../colors'

const FAULT_TYPES = ['Hotspots', 'GTA', 'String', 'suciedad']

// Etiqueta dentro del slice — solo si es suficientemente grande
const CustomLabel = ({ cx, cy, midAngle, innerRadius, outerRadius, percent }) => {
  if (percent < 0.05) return null
  const RADIAN = Math.PI / 180
  const r = innerRadius + (outerRadius - innerRadius) * 0.55
  const x = cx + r * Math.cos(-midAngle * RADIAN)
  const y = cy + r * Math.sin(-midAngle * RADIAN)
  return (
    <text x={x} y={y} fill="white" textAnchor="middle"
      dominantBaseline="central" fontSize={11} fontWeight={700}
      fontFamily="Inter, sans-serif">
      {`${(percent * 100).toFixed(0)}%`}
    </text>
  )
}

const CustomTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null
  const { name, value } = payload[0]
  return (
    <div style={{
      background: '#21253a', border: '1px solid #2e3347',
      borderRadius: 8, padding: '8px 12px', fontSize: 13,
    }}>
      <span style={{ color: '#8b92a8' }}>{name}: </span>
      <span style={{ color: 'white', fontWeight: 600 }}>{value} paneles</span>
    </div>
  )
}

export default function SidebarMetrics({ panels }) {
  const [width, setWidth] = useState(280)
  const dragging = useRef(false)
  const startX = useRef(0)
  const startW = useRef(0)

  const onMouseDown = (e) => {
    dragging.current = true
    startX.current = e.clientX
    startW.current = width

    const onMove = (e) => {
      if (!dragging.current) return
      const newW = Math.min(Math.max(startW.current + e.clientX - startX.current, 220), 520)
      setWidth(newW)
    }
    const onUp = () => {
      dragging.current = false
      window.removeEventListener('mousemove', onMove)
      window.removeEventListener('mouseup', onUp)
    }
    window.addEventListener('mousemove', onMove)
    window.addEventListener('mouseup', onUp)
  }

  const chartWidth = width - 40

  const total = panels.length
  const ok    = panels.filter(p => p.status === 'Bueno').length
  const fail  = total - ok
  const maint = panels.filter(p => p.maintenance_status === 'En mantenimiento').length

  const counts = {}
  FAULT_TYPES.forEach(t => { counts[t] = 0 })
  panels.forEach(p => { if (counts[p.status] !== undefined) counts[p.status]++ })

  const generalData = [
    { name: 'Bueno',  value: ok,   color: STATUS_COLORS.Bueno },
    { name: 'Fallos', value: fail, color: '#ef4444' },
  ].filter(d => d.value > 0)

  const faultData = FAULT_TYPES
    .filter(t => counts[t] > 0)
    .map(t => ({ name: STATUS_LABELS[t], value: counts[t], color: STATUS_COLORS[t] }))

  return (
    <div className="sidebar-metrics" style={{ width }}>

      {/* Borde arrastrable */}
      <div className="sidebar-resize-handle" onMouseDown={onMouseDown} />

      <h3>Resumen</h3>

      {/* Tarjetas */}
      <div className="metric-cards">
        <div className="metric-card">
          <span className="metric-label">Total paneles</span>
          <span className="metric-value">{total}</span>
        </div>
        <div className="metric-card ok">
          <span className="metric-label">Sin fallas</span>
          <span className="metric-value" style={{ color: 'var(--success)' }}>{ok}</span>
        </div>
        <div className="metric-card fail">
          <span className="metric-label">Con fallas</span>
          <span className="metric-value" style={{ color: 'var(--danger)' }}>{fail}</span>
        </div>
        <div className="metric-card">
          <span className="metric-label">En mantenimiento</span>
          <span className="metric-value" style={{ color: STATUS_COLORS.Mantenimiento }}>{maint}</span>
        </div>
      </div>

      {/* Gráfico 1 — General */}
      <h4>Distribución general</h4>
      <PieChart width={chartWidth} height={chartWidth * 0.67}>
        <Pie
          data={generalData}
          cx={chartWidth / 2} cy={chartWidth * 0.33}
          outerRadius={chartWidth * 0.28}
          dataKey="value"
          labelLine={false}
          label={CustomLabel}
        >
          {generalData.map((e, i) => <Cell key={i} fill={e.color} stroke="none" />)}
        </Pie>
        <Tooltip content={<CustomTooltip />} />
      </PieChart>

      {/* Leyenda — solo color y nombre */}
      <div className="chart-legend">
        {generalData.map((e, i) => (
          <div key={i} className="legend-item">
            <span className="legend-dot" style={{ background: e.color }} />
            <span className="legend-label">{e.name}</span>
          </div>
        ))}
      </div>

      {/* Gráfico 2 — Fallos */}
      {faultData.length > 0 && (
        <>
          <h4>Tipos de fallas</h4>
          <PieChart width={chartWidth} height={chartWidth * 0.67}>
            <Pie
              data={faultData}
              cx={chartWidth / 2} cy={chartWidth * 0.33}
              outerRadius={chartWidth * 0.28}
              dataKey="value"
              labelLine={false}
              label={CustomLabel}
            >
              {faultData.map((e, i) => <Cell key={i} fill={e.color} stroke="none" />)}
            </Pie>
            <Tooltip content={<CustomTooltip />} />
          </PieChart>

          {/* Leyenda — solo color y nombre */}
          <div className="chart-legend">
            {faultData.map((e, i) => (
              <div key={i} className="legend-item">
                <span className="legend-dot" style={{ background: e.color }} />
                <span className="legend-label">{e.name}</span>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
