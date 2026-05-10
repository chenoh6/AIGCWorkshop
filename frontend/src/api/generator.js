import axios from 'axios'
const api = axios.create({ baseURL: '/api' })

export function composePrompt(data) {
  return api.post('/generator/compose', data)
}
