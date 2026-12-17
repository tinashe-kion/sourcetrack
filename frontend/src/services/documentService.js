import { apiRequest, sendJson } from './apiClient'

export function listDocuments() {
  return apiRequest('/documents')
}

export function getDocument(id) {
  return apiRequest(`/documents/${id}`)
}

export function uploadDocument(file, tags = '') {
  const form = new FormData()
  form.append('file', file)
  form.append('tags', tags)
  return apiRequest('/documents', { method: 'POST', body: form })
}

export function addTextDocument(title, content, tags = []) {
  return sendJson('/documents/text', 'POST', { title, content, tags })
}

export function deleteDocument(id) {
  return apiRequest(`/documents/${id}`, { method: 'DELETE' })
}

export function getSummary(id) {
  return apiRequest(`/documents/${id}/summary`)
}
