import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export function mergeByTags(tagSelections) {
  return api.post('/workbench/merge', { tag_selections: tagSelections })
}
