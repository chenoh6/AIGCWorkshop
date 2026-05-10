import axios from 'axios'
const api = axios.create({ baseURL: '/api' })

export function listCharacterCards(params) {
  return api.get('/character-cards', { params })
}

export function fetchCharacterCard(id) {
  return api.get(`/character-cards/${id}`)
}

export function extractCharacterCard(assetId) {
  return api.post(`/character-cards/extract/${assetId}`)
}

export function deleteCharacterCard(id) {
  return api.delete(`/character-cards/${id}`)
}
