import { apiRequest } from './apiClient'

export async function fetchSources() {
  const data = await apiRequest('/sources', {
    method: 'GET',
  })
  return Array.isArray(data) ? data : data.sources || []
}

export async function uploadSourceFile(file) {
  const formData = new FormData()
  formData.append('file', file)

  return apiRequest('/sources/upload', {
    method: 'POST',
    body: formData,
  })
}

export async function addSourceTextOrUrl({ title, content, source_type }) {
  return apiRequest('/sources', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      title: title.trim() || 'Untitled Note',
      content,
      source_type,
    }),
  })
}
