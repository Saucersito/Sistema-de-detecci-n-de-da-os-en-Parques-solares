import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { getProjects, deleteProject, updateProject } from '../api'
import { useTheme } from '../ThemeContext'

export default function HomePage() {
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()
  const { theme, toggleTheme } = useTheme()

  useEffect(() => { loadProjects() }, [])

  const loadProjects = async () => {
    try {
      const data = await getProjects()
      const sorted = data.sort((a, b) => {
        if (!a.last_date) return 1
        if (!b.last_date) return -1
        return new Date(b.last_date) - new Date(a.last_date)
      })
      setProjects(sorted)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async (e, id) => {
    e.stopPropagation()
    if (!confirm('¿Eliminar este proyecto permanentemente?')) return
    await deleteProject(id)
    loadProjects()
  }

  const handleEdit = async (e, id, currentName) => {
    e.stopPropagation()
    const name = prompt('Nuevo nombre del proyecto:', currentName)
    if (!name || name === currentName) return
    await updateProject(id, name)
    loadProjects()
  }

  return (
    <div className="home">

      {/* Botón tema */}
      <button
        onClick={toggleTheme}
        title={theme === 'dark' ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'}
        style={{
          position: 'fixed', top: 16, right: 20, zIndex: 999,
          background: 'var(--card)', border: '1px solid var(--border)',
          borderRadius: 8, padding: '6px 12px', fontSize: 18,
          cursor: 'pointer', boxShadow: 'var(--shadow-sm)',
        }}
      >
        {theme === 'dark' ? '☀️' : '🌙'}
      </button>

      {/* Hero */}
      <div className="home-hero">
        <div className="hero-badge">⚡ IA aplicada a energía solar</div>
        <h1>
          Inspección inteligente de<br />
          <span>paneles solares</span>
        </h1>
        <p>Visión por computadora · Detección automática de fallas · Reportes técnicos</p>
      </div>

      {/* Projects */}
      <div className="home-projects">
        <div className="section-header">
          <h2>Proyectos analizados</h2>
          {!loading && (
            <span className="project-count">{projects.length} proyectos</span>
          )}
        </div>

        {loading ? (
          <div className="loading-screen" style={{ height: 'auto', paddingTop: '60px' }}>
            <div className="loading-spinner" />
            <p className="loading-text">Cargando proyectos...</p>
          </div>
        ) : projects.length === 0 ? (
          <p className="empty-text">
            No hay proyectos registrados aún.<br />
            Analiza un parque solar desde la aplicación de escritorio.
          </p>
        ) : (
          <div className="projects-grid">
            {projects.map(p => (
              <div
                key={p.id}
                className="project-card"
                onClick={() => navigate(`/project/${p.id}`)}
              >
                <div className="card-header">
                  <span className="card-name">{p.name}</span>
                  <div className="card-actions">
                    <button
                      title="Editar nombre"
                      onClick={(e) => handleEdit(e, p.id, p.name)}
                    >✏️</button>
                    <button
                      title="Eliminar proyecto"
                      onClick={(e) => handleDelete(e, p.id)}
                    >🗑️</button>
                  </div>
                </div>

                <span className="card-date">
                  📅 {p.last_date ? p.last_date.split('T')[0] : 'Sin análisis'}
                </span>

                <span className="card-arrow">→</span>
              </div>
            ))}
          </div>
        )}
      </div>

    </div>
  )
}
