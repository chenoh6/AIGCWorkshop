import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export function analyzePrompt(data) {
  return api.post('/prompt/analyze', data)
}

export function batchImport(items) {
  return api.post('/prompt/batch-import', { items })
}
