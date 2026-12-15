import { apiRequest } from './apiClient'

export async function askQuestion(question, sources = []) {
  const sourceIds = sources.map((s) => s.id)

  const data = await apiRequest('/query', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      question: question.trim(),
      source_ids: sourceIds,
    }),
  })

  return {
    answer: data.answer || '',
    citations: Array.isArray(data.citations) ? data.citations : [],
  }
}
