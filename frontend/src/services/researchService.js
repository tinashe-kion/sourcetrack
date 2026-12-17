import { sendJson } from './apiClient'

/** Turns an empty selection into "all my sources". */
function ids(documentIds) {
  return documentIds && documentIds.length ? documentIds : null
}

export function askQuestion(question, documentIds) {
  return sendJson('/query', 'POST', { question, document_ids: ids(documentIds) })
}

export function askWithBridge(question, documentIds) {
  return sendJson('/research/bridge', 'POST', { question, document_ids: ids(documentIds) })
}

export function reviewDraft(draft, mode, documentIds) {
  return sendJson('/research/review', 'POST', { draft, mode, document_ids: ids(documentIds) })
}

export function compareSources(topic, documentIds) {
  return sendJson('/research/compare', 'POST', { topic, document_ids: ids(documentIds) })
}

export function vivaTurn(topic, history, documentIds) {
  return sendJson('/research/viva', 'POST', { topic, history, document_ids: ids(documentIds) })
}

export function auditDocument(documentId) {
  return sendJson('/research/audit', 'POST', { document_id: documentId })
}

export function explainLevels(topic, documentIds) {
  return sendJson('/research/explain', 'POST', { topic, document_ids: ids(documentIds) })
}

export function buildGraph(question, documentIds) {
  return sendJson('/research/graph', 'POST', { question, document_ids: ids(documentIds) })
}
