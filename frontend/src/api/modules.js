import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export function fetchModules(params) { return api.get('/modules', { params }) }
export function fetchModule(id) { return api.get(`/modules/${id}`) }
export function createModule(data) { return api.post('/modules', data) }
export function updateModule(id, data) { return api.put(`/modules/${id}`, data) }
export function deleteModule(id) { return api.delete(`/modules/${id}`) }
export function fetchAllTags() { return api.get('/modules/tags/all') }
