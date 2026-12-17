/** How each grounding label is shown. Facts get grey/green/blue, opinions always amber. */
export const GROUNDING = {
  direct_quote: { text: 'Direct quote', badge: 'badge-green' },
  paraphrase: { text: 'Paraphrase', badge: 'badge' },
  synthesis: { text: 'Synthesis', badge: 'badge-blue' },
  opinion: { text: 'Opinion', badge: 'badge-amber' },
}

export const OPINION_KIND = {
  lecturer: 'Lecturer opinion',
  reviewer: 'Reviewer opinion',
  examiner: 'Examiner feedback',
  auditor: 'Auditor assessment',
  outside_background: 'Outside background',
  opinion: 'Analyst opinion',
}

export function formatDate(value) {
  return new Date(value).toLocaleDateString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  })
}

export function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}
