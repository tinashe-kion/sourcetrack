const MOCK_SOURCES = [
  {
    id: 'src_001',
    title: 'lecture-04-mcp-architecture.pdf',
    source_type: 'pdf',
    chunk_count: 24,
    status: 'ready',
    uploaded_at: '2026-12-14T10:15:00Z',
  },
  {
    id: 'src_002',
    title: 'agent-sdk-notes.md',
    source_type: 'md',
    chunk_count: 11,
    status: 'ready',
    uploaded_at: '2026-12-14T11:30:00Z',
  },
]

export async function fetchSources() {
  await new Promise((r) => setTimeout(r, 300))
  return [...MOCK_SOURCES]
}

export async function uploadSourceFile(file) {
  await new Promise((r) => setTimeout(r, 600))
  const ext = file.name.split('.').pop()?.toLowerCase() || 'txt'
  const newSource = {
    id: `src_${Date.now()}`,
    title: file.name,
    source_type: ['pdf', 'md', 'txt'].includes(ext) ? ext : 'txt',
    chunk_count: Math.max(1, Math.ceil(file.size / 1500)),
    status: 'ready',
    uploaded_at: new Date().toISOString(),
  }
  MOCK_SOURCES.unshift(newSource)
  return newSource
}

export async function addSourceTextOrUrl({ title, content, source_type }) {
  await new Promise((r) => setTimeout(r, 500))
  const newSource = {
    id: `src_${Date.now()}`,
    title: title.trim() || 'Untitled Note',
    source_type,
    chunk_count: Math.max(1, Math.ceil(content.length / 500)),
    status: 'ready',
    uploaded_at: new Date().toISOString(),
  }
  MOCK_SOURCES.unshift(newSource)
  return newSource
}