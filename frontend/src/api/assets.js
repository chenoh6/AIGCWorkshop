import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export function listAssets(params) {
  return api.get('/assets', { params })
}

export function fetchAsset(id) {
  return api.get(`/assets/${id}`)
}

export function createAsset(formData) {
  return api.post('/assets', formData)
}

export function deleteAsset(id) {
  return api.delete(`/assets/${id}`)
}

export function setAssetTags(assetId, tagIds) {
  return api.post(`/tags/assets/${assetId}`, { tag_ids: tagIds })
}

export function updateAssetAnalysis(assetId, analysis) {
  return api.put(`/assets/${assetId}/analysis`, { analysis })
}
