import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export function uploadImages(files) {
  const fd = new FormData()
  files.forEach(f => fd.append('files', f))
  return api.post('/gallery/upload', fd)
}

export function saveAnalysis(id, data) {
  return api.put(`/gallery/${id}/analyze`, data)
}

export function fetchImages(params) {
  return api.get('/gallery', { params })
}

export function fetchImage(id) {
  return api.get(`/gallery/${id}`)
}

export function deleteImage(id) {
  return api.delete(`/gallery/${id}`)
}

export function analyzeImageWithAI(id) {
  return api.post(`/gallery/${id}/analyze-with-ai`)
}

export function getAIKey() {
  return api.get('/gallery/ai-key')
}

export function setAIKey(key) {
  const fd = new FormData()
  fd.append('key', key)
  return api.post('/gallery/ai-key', fd)
}