import { apiRequest, sendJson } from './apiClient'

export function listBriefs() {
  return apiRequest('/briefs')
}

export function createBrief(question, documentIds) {
  return sendJson('/briefs', 'POST', {
    question,
    document_ids: documentIds.length ? documentIds : null,
  })
}

export function refreshBrief(id, documentIds) {
  return sendJson(`/briefs/${id}/refresh`, 'POST', {
    document_ids: documentIds.length ? documentIds : null,
  })
}

export function deleteBrief(id) {
  return apiRequest(`/briefs/${id}`, { method: 'DELETE' })
}
