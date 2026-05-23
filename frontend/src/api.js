import axios from 'axios'

const BASE = import.meta.env.VITE_API_URL || ''
const api = axios.create({ baseURL: `${BASE}/api` })

export const getProjects = () => api.get('/projects').then(r => r.data)
export const getProjectDetail = (id) => api.get(`/project/${id}`).then(r => r.data)
export const deleteProject = (id) => api.delete(`/project/${id}`).then(r => r.data)
export const updateProject = (id, name) => api.put(`/project/${id}`, { name }).then(r => r.data)

export const imageUrl = (id) => `${BASE}/api/project/${id}/image`
export const cropUrl = (projectId, idx) => `${BASE}/api/project/${projectId}/panel/${idx}/crop`
export const reportUrl = (id) => `${BASE}/api/project/${id}/report`

export const updatePanelMaintenance = (payload) =>
  api.post('/panel/maintenance', payload).then(r => r.data)
