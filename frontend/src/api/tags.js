import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export function listTags() {
  return api.get('/tags')
}

export function createTag(name) {
  return api.post('/tags', { name })
}

export function deleteTag(id) {
  return api.delete(`/tags/${id}`)
}

export function getImageTags(imageId) {
  return api.get(`/tags/images/${imageId}`)
}

export function setImageTags(imageId, tagIds) {
  return api.post(`/tags/images/${imageId}`, { tag_ids: tagIds })
}
