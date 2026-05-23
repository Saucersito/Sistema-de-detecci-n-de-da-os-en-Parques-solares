import { useState } from 'react'
import { STATUS_COLORS, STATUS_LABELS } from '../colors'

const FAULT_TYPES = ['GTA', 'Hotspots', 'String', 'suciedad']

export default function SidebarPanelList({ panels, filters, selectedIndex, onPanelClick }) {
  const [expanded, setExpanded] = useState({
    GTA: false, Hotspots: false, String: false, suciedad: false, Mantenimiento: false,
  })

  const toggleExpand = (type) => setExpanded(e => ({ ...e, [type]: !e[type] }))

  const indexed = panels.map((p, i) => ({ ...p, idx: i }))

  const grouped = {}
  FAULT_TYPES.forEach(type => {
    grouped[type] = indexed.filter(p => p.status === type)
  })

  const maintenanceGroup = indexed.filter(
    p => p.maintenance_status === 'En mantenimiento'
  )

  const hasAnyFault = FAULT_TYPES.some(t => grouped[t].length > 0 && filters[t])
  const hasMaintenance = maintenanceGroup.length > 0 && filters.Mantenimiento

  return (
    <div className="sidebar-panels">
      <h3>Paneles con fallas</h3>

      {!hasAnyFault && !hasMaintenance && (
        <p style={{ color: '#666', fontSize: '13px' }}>No hay paneles visibles.</p>
      )}

      {FAULT_TYPES.map(type => {
        const group = grouped[type]
        if (group.length === 0 || !filters[type]) return null

        return (
          <div key={type} className="fault-group">
            <div
              className="fault-group-header"
              style={{ borderLeft: `4px solid ${STATUS_COLORS[type]}` }}
              onClick={() => toggleExpand(type)}
            >
              <span>{expanded[type] ? '▼' : '▶'} {STATUS_LABELS[type]}</span>
              <span className="fault-count">{group.length}</span>
            </div>

            {expanded[type] && group.map(p => (
              <div
                key={p.idx}
                className={`panel-item ${selectedIndex === p.idx ? 'selected' : ''}`}
                onClick={() => onPanelClick(p.idx)}
              >
                Panel #{p.id}
                {p.maintenance_status === 'En mantenimiento' && (
                  <span className="panel-item-tag" title="En mantenimiento">🔧</span>
                )}
              </div>
            ))}
          </div>
        )
      })}

      {hasMaintenance && (
        <div className="fault-group">
          <div
            className="fault-group-header"
            style={{ borderLeft: `4px solid ${STATUS_COLORS.Mantenimiento}` }}
            onClick={() => toggleExpand('Mantenimiento')}
          >
            <span>{expanded.Mantenimiento ? '▼' : '▶'} {STATUS_LABELS.Mantenimiento}</span>
            <span className="fault-count">{maintenanceGroup.length}</span>
          </div>

          {expanded.Mantenimiento && maintenanceGroup.map(p => (
            <div
              key={`mant-${p.idx}`}
              className={`panel-item ${selectedIndex === p.idx ? 'selected' : ''}`}
              onClick={() => onPanelClick(p.idx)}
            >
              Panel #{p.id}
              <span
                className="panel-item-status-dot"
                style={{ background: STATUS_COLORS[p.status] }}
                title={STATUS_LABELS[p.status] || p.status}
              />
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
