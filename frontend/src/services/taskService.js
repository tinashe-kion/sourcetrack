import { apiRequest, sendJson } from './apiClient'

export function listTasks() {
  return apiRequest('/tasks')
}

export function extractTasks(documentIds) {
  return sendJson('/tasks/extract', 'POST', {
    document_ids: documentIds.length ? documentIds : null,
  })
}

export function updateTask(id, changes) {
  return sendJson(`/tasks/${id}`, 'PATCH', changes)
}

export function deleteTask(id) {
  return apiRequest(`/tasks/${id}`, { method: 'DELETE' })
}
