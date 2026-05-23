import { useState, useEffect, useRef } from 'react'
import { cropUrl, updatePanelMaintenance } from '../api'
import { STATUS_COLORS, STATUS_LABELS } from '../colors'

const EDITABLE_STATUSES = ['Bueno', 'GTA', 'Hotspots', 'String', 'suciedad']

const formatNow = () => {
  const d = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ` +
         `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

const formatCoord = (v) => {
  if (v === null || v === undefined) return null
  const n = Number(v)
  if (Number.isNaN(n)) return null
  return n.toFixed(6)
}

export default function PanelDetailModal({ projectId, panels, index, filters, onClose, onNavigate, onPanelUpdate }) {
  const panel = panels[index]

  const [status, setStatus] = useState(panel?.status)
  const [maintenanceStatus, setMaintenanceStatus] = useState(panel?.maintenance_status || null)
  const [history, setHistory] = useState(panel?.maintenance_history || [])
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [showStatusMenu, setShowStatusMenu] = useState(false)
  const menuRef = useRef(null)

  useEffect(() => {
    setStatus(panel?.status)
    setMaintenanceStatus(panel?.maintenance_status || null)
    setHistory(panel?.maintenance_history || [])
    setError(null)
    setShowStatusMenu(false)
  }, [index, panel])

  useEffect(() => {
    if (!showStatusMenu) return
    const onClickOutside = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) {
        setShowStatusMenu(false)
      }
    }
    document.addEventListener('mousedown', onClickOutside)
    return () => document.removeEventListener('mousedown', onClickOutside)
  }, [showStatusMenu])

  if (!panel) return null

  const visiblePanels = panels
    .map((p, i) => ({ ...p, idx: i }))
    .filter(p => filters[p.status])

  const visiblePos = visiblePanels.findIndex(p => p.idx === index)

  const goNext = () => {
    if (visiblePos < visiblePanels.length - 1)
      onNavigate(visiblePanels[visiblePos + 1].idx)
  }

  const goPrev = () => {
    if (visiblePos > 0)
      onNavigate(visiblePanels[visiblePos - 1].idx)
  }

  const color = STATUS_COLORS[status] || '#ffffff'
  const label = STATUS_LABELS[status] || status

  const lat = formatCoord(panel.lat)
  const lon = formatCoord(panel.lon)
  const isFault = status && status !== 'Bueno'
  const inMaintenance = maintenanceStatus === 'En mantenimiento'

  const persistChanges = async ({ newStatus, newMaintenance, newHistory }) => {
    setSaving(true)
    setError(null)

    try {
      await updatePanelMaintenance({
        project_id: Number(projectId),
        panel_id: panel.id,
        db_id: panel.db_id,
        status: newStatus,
        maintenance_status: newMaintenance,
        maintenance_history: newHistory,
      })

      setStatus(newStatus)
      setMaintenanceStatus(newMaintenance)
      setHistory(newHistory)

      onPanelUpdate?.(index, {
        status: newStatus,
        maintenance_status: newMaintenance,
        maintenance_history: newHistory,
      })
      return true
    } catch (e) {
      setError(e?.response?.data?.detail || 'Error guardando cambios')
      return false
    } finally {
      setSaving(false)
    }
  }

  const toggleMaintenance = async () => {
    const newMaintenance = inMaintenance ? 'Arreglado' : 'En mantenimiento'
    const action = inMaintenance ? 'Marcado como arreglado' : 'Enviado a mantenimiento'
    const newStatus = inMaintenance ? 'Bueno' : status
    const newHistory = [...history, { action, date: formatNow() }]
    await persistChanges({ newStatus, newMaintenance, newHistory })
  }

  const changeStatus = async (newStatus) => {
    setShowStatusMenu(false)
    if (newStatus === status) return

    const action = `Estado cambiado: ${STATUS_LABELS[status] || status} → ${STATUS_LABELS[newStatus] || newStatus}`
    const newHistory = [...history, { action, date: formatNow() }]

    let newMaintenance = maintenanceStatus
    if (newStatus === 'Bueno' && maintenanceStatus === 'En mantenimiento') {
      newMaintenance = 'Arreglado'
    }

    await persistChanges({ newStatus, newMaintenance, newHistory })
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={e => e.stopPropagation()}>

        <button className="modal-close" onClick={onClose}>✕</button>

        <h3>Panel #{panel.id}</h3>

        <div className="modal-img-container">
          <img
            src={cropUrl(projectId, index)}
            alt={`Panel ${panel.id}`}
            className="modal-img"
            onError={(e) => { e.target.style.display = 'none' }}
          />
        </div>

        <div className="modal-status-row">
          <div className="modal-status" style={{ color }}>
            ● {label}
          </div>

          <div className="status-edit-wrapper" ref={menuRef}>
            <button
              className="status-edit-btn"
              onClick={() => setShowStatusMenu(s => !s)}
              disabled={saving}
              title="Editar estado del panel"
            >
              ✎ Editar estado
            </button>

            {showStatusMenu && (
              <div className="status-edit-menu">
                {EDITABLE_STATUSES.map(s => (
                  <button
                    key={s}
                    className={`status-edit-item ${s === status ? 'current' : ''}`}
                    onClick={() => changeStatus(s)}
                    disabled={saving}
                  >
                    <span
                      className="status-edit-dot"
                      style={{ background: STATUS_COLORS[s] }}
                    />
                    {STATUS_LABELS[s] || s}
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>

        {(lat || lon) && (
          <div className="modal-georef">
            <div className="modal-section-title">Georreferencia</div>
            <div className="modal-georef-row">
              <span>Latitud</span><b>{lat ?? '—'}</b>
            </div>
            <div className="modal-georef-row">
              <span>Longitud</span><b>{lon ?? '—'}</b>
            </div>
          </div>
        )}

        <div className="modal-maintenance">
          <div className="modal-section-title">Mantenimiento</div>
          <div className="modal-maintenance-state">
            Estado: <b>{maintenanceStatus || 'Sin registro'}</b>
          </div>

          {isFault && (
            <button
              className={`maintenance-btn ${inMaintenance ? 'fix' : 'send'}`}
              onClick={toggleMaintenance}
              disabled={saving}
            >
              {saving
                ? 'Guardando...'
                : inMaintenance
                  ? 'Marcar como arreglado'
                  : 'Enviar a mantenimiento'}
            </button>
          )}

          {error && <div className="maintenance-error">{error}</div>}

          <div className="maintenance-history">
            {history.length === 0 ? (
              <div className="maintenance-empty">Sin movimientos registrados.</div>
            ) : (
              history.map((item, i) => (
                <div key={i} className="maintenance-history-item">
                  <span className="maintenance-date">{item.date}</span>
                  <span className="maintenance-action">{item.action}</span>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="modal-nav">
          <button onClick={goPrev} disabled={visiblePos <= 0}>← Anterior</button>
          <span>{visiblePos + 1} / {visiblePanels.length}</span>
          <button onClick={goNext} disabled={visiblePos >= visiblePanels.length - 1}>Siguiente →</button>
        </div>

      </div>
    </div>
  )
}
