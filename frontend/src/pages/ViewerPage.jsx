import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Home, BarChart2, SlidersHorizontal, FileDown, ChevronDown, MapPin, Image as ImageIcon } from 'lucide-react'
import { getProjectDetail, imageUrl, reportUrl } from '../api'
import { STATUS_COLORS, STATUS_LABELS } from '../colors'
import PanelViewer from '../components/PanelViewer'
import MapView from '../components/MapView'
import SidebarMetrics from '../components/SidebarMetrics'
import SidebarPanelList from '../components/SidebarPanelList'
import PanelDetailModal from '../components/PanelDetailModal'
import { useTheme } from '../ThemeContext'

export default function ViewerPage() {
  const { id } = useParams()
  const navigate = useNavigate()

  const [panels, setPanels] = useState([])
  const [origSize, setOrigSize] = useState({ w: 0, h: 0 })
  const [loading, setLoading] = useState(true)
  const [selectedIndex, setSelectedIndex] = useState(null)
  const [showMetrics, setShowMetrics] = useState(false)
  const [showFilters, setShowFilters] = useState(false)
  const [viewMode, setViewMode] = useState('ortho') // 'ortho' | 'map'
  const { theme, toggleTheme } = useTheme()
  const [filters, setFilters] = useState({
    Bueno: true, Hotspots: true, GTA: true, String: true, suciedad: true,
    Mantenimiento: true,
  })

  useEffect(() => { loadProject() }, [id])

  const loadProject = async () => {
    try {
      const data = await getProjectDetail(id)
      const panelsWithId = (data.panels || []).map((p, i) => ({
        ...p,
        id: p.id ?? i + 1,
      }))
      setPanels(panelsWithId)
      setOrigSize({ w: data.orig_width || 0, h: data.orig_height || 0 })
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const handlePanelUpdate = (idx, patch) => {
    setPanels(prev => prev.map((p, i) => i === idx ? { ...p, ...patch } : p))
  }

  const toggleFilter = (status) => setFilters(f => ({ ...f, [status]: !f[status] }))

  const failCount = panels.filter(p => p.status !== 'Bueno').length
  const maintCount = panels.filter(p => p.maintenance_status === 'En mantenimiento').length

  if (loading) return (
    <div className="loading-screen">
      <div className="loading-spinner" />
      <p className="loading-text">Cargando proyecto...</p>
    </div>
  )

  return (
    <div className="viewer-page">

      {/* Toolbar */}
      <div className="toolbar">
        <button className="toolbar-btn" onClick={() => navigate('/')}>
          <Home size={15} /> Inicio
        </button>

        <div className="toolbar-divider" />

        <button
          className={`toolbar-btn ${showMetrics ? 'active' : ''}`}
          onClick={() => setShowMetrics(m => !m)}
        >
          <BarChart2 size={15} /> Métricas
        </button>

        <div className="filter-wrapper">
          <button
            className={`toolbar-btn ${showFilters ? 'active' : ''}`}
            onClick={() => setShowFilters(f => !f)}
          >
            <SlidersHorizontal size={15} /> Filtros <ChevronDown size={13} />
          </button>

          {showFilters && (
            <div className="filter-menu">
              <div className="filter-menu-title">Mostrar estados</div>
              {Object.keys(filters).map(status => (
                <label key={status} className="filter-item">
                  <input
                    type="checkbox"
                    checked={filters[status]}
                    onChange={() => toggleFilter(status)}
                  />
                  <span
                    className="filter-dot"
                    style={{ background: STATUS_COLORS[status] }}
                  />
                  {STATUS_LABELS[status]}
                </label>
              ))}
            </div>
          )}
        </div>

        <button
          className={`toolbar-btn ${viewMode === 'map' ? 'active' : ''}`}
          onClick={() => setViewMode(v => v === 'map' ? 'ortho' : 'map')}
          title={viewMode === 'map' ? 'Ver ortomosaico' : 'Ver geolocalización'}
        >
          {viewMode === 'map'
            ? <><ImageIcon size={15} /> Ortomosaico</>
            : <><MapPin size={15} /> Geolocalización</>
          }
        </button>

        <button
          className="toolbar-btn"
          onClick={() => window.open(reportUrl(id), '_blank')}
        >
          <FileDown size={15} /> Exportar PDF
        </button>

        <button
          className="toolbar-btn"
          onClick={toggleTheme}
          title={theme === 'dark' ? 'Modo claro' : 'Modo oscuro'}
        >
          {theme === 'dark' ? '☀️' : '🌙'}
        </button>

        <div className="toolbar-right">
          <span className="panel-counter">
            {panels.length} paneles · {failCount} fallas · {maintCount} en mant.
          </span>
        </div>
      </div>

      {/* Contenido principal */}
      <div className="viewer-content">

        {showMetrics && <SidebarMetrics panels={panels} />}

        <div className="viewer-center">
          {viewMode === 'ortho' ? (
            <PanelViewer
              imageUrl={imageUrl(id)}
              panels={panels}
              filters={filters}
              selectedIndex={selectedIndex}
              onPanelClick={setSelectedIndex}
              origSize={origSize}
            />
          ) : (
            <MapView
              panels={panels}
              filters={filters}
              selectedIndex={selectedIndex}
              onPanelClick={setSelectedIndex}
            />
          )}
        </div>

        <SidebarPanelList
          panels={panels}
          filters={filters}
          selectedIndex={selectedIndex}
          onPanelClick={setSelectedIndex}
        />
      </div>

      {selectedIndex !== null && (
        <PanelDetailModal
          projectId={id}
          panels={panels}
          index={selectedIndex}
          filters={filters}
          onClose={() => setSelectedIndex(null)}
          onNavigate={setSelectedIndex}
          onPanelUpdate={handlePanelUpdate}
        />
      )}
    </div>
  )
}
