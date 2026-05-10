import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export function fetchTemplates(params) { return api.get('/templates', { params }) }
export function fetchTemplate(id) { return api.get(`/templates/${id}`) }
export function createTemplate(data) { return api.post('/templates', data) }
export function deleteTemplate(id) { return api.delete(`/templates/${id}`) }
