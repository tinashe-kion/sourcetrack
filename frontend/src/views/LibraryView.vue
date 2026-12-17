<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useLibrary } from '@/stores/library'
import { deleteDocument, getSummary } from '@/services/documentService'
import { listTasks } from '@/services/taskService'
import { formatDate, formatSize } from '@/utils/labels'
import EmptyState from '@/components/EmptyState.vue'
import FactList from '@/components/FactList.vue'

const library = useLibrary()
const router = useRouter()
const search = ref('')
const typeFilter = ref('all')
const openTasks = ref(0)

const summary = ref(null)
const summaryFor = ref(null)
const summaryLoading = ref(false)
const summaryError = ref('')

const filtered = computed(() => {
  const words = search.value.trim().toLowerCase()
  return library.documents.filter((doc) => {
    const matchesType = typeFilter.value === 'all' || doc.source_type === typeFilter.value
    const haystack = `${doc.title} ${doc.tags.join(' ')}`.toLowerCase()
    return matchesType && (!words || haystack.includes(words))
  })
})

const totals = computed(() => ({
  sources: library.documents.length,
  pages: library.documents.reduce((sum, d) => sum + d.page_count, 0),
  chunks: library.documents.reduce((sum, d) => sum + d.chunk_count, 0),
}))

onMounted(async () => {
  try {
    const tasks = await listTasks()
    openTasks.value = tasks.filter((t) => t.status === 'open').length
  } catch {
    openTasks.value = 0
  }
})

async function showSummary(doc) {
  summaryFor.value = doc
  summary.value = null
  summaryError.value = ''
  summaryLoading.value = true
  try {
    summary.value = await getSummary(doc.id)
  } catch (err) {
    summaryError.value = err.message
  } finally {
    summaryLoading.value = false
  }
}

async function remove(doc) {
  if (!confirm(`Delete "${doc.title}"? This removes its text and citations.`)) return
  try {
    await deleteDocument(doc.id)
    if (summaryFor.value?.id === doc.id) summaryFor.value = null
    await library.loadDocuments()
  } catch (err) {
    library.error = err.message
  }
}

function clearFilters() {
  search.value = ''
  typeFilter.value = 'all'
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1>Sources</h1>
        <p>Everything you have uploaded. Every answer in SourceTrack cites these documents.</p>
      </div>
    </div>

    <div class="metrics">
      <div class="card metric">
        <p class="muted small">Sources</p>
        <p class="value num">{{ totals.sources }}</p>
      </div>
      <div class="card metric">
        <p class="muted small">Pages</p>
        <p class="value num">{{ totals.pages }}</p>
      </div>
      <div class="card metric">
        <p class="muted small">Passages indexed</p>
        <p class="value num">{{ totals.chunks }}</p>
      </div>
      <RouterLink to="/tasks" class="card metric link">
        <p class="muted small">Open sprint tasks</p>
        <p class="value num">{{ openTasks }}</p>
      </RouterLink>
    </div>

    <div class="card">
      <div class="toolbar">
        <input
          v-model="search"
          class="input search"
          placeholder="Search by title or tag, e.g. nursing"
        />
        <select v-model="typeFilter" class="select type">
          <option value="all">All types</option>
          <option value="pdf">PDF</option>
          <option value="docx">DOCX</option>
          <option value="txt">TXT</option>
          <option value="md">Markdown</option>
        </select>
      </div>

      <p v-if="library.error" class="alert alert-error inset">{{ library.error }}</p>
      <p v-if="library.loading" class="muted inset">Loading sources…</p>

      <div v-else-if="!library.documents.length && !library.error" class="inset">
        <EmptyState
          title="No sources yet"
          text="Upload a PDF, Word file or notes. SourceTrack splits them into passages so every answer can point to the exact words."
        >
          <button class="btn btn-primary" @click="library.showAddSource = true">
            + Add your first source
          </button>
        </EmptyState>
      </div>

      <div v-else-if="!filtered.length" class="inset">
        <EmptyState
          title="No sources match"
          :text="`Nothing matches “${search}” with this filter.`"
        >
          <button class="btn" @click="clearFilters">Clear filters</button>
        </EmptyState>
      </div>

      <div v-else class="table-wrap">
        <table class="table">
          <thead>
            <tr>
              <th>Title</th>
              <th>Type</th>
              <th class="right wide-only">Pages</th>
              <th class="right">Passages</th>
              <th class="right wide-only">Size</th>
              <th>Uploaded</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="doc in filtered" :key="doc.id">
              <td>
                <RouterLink :to="`/documents/${doc.id}`" class="doc-title">{{
                  doc.title
                }}</RouterLink>
                <div v-if="doc.tags.length" class="row tags">
                  <span v-for="tag in doc.tags" :key="tag" class="badge">{{ tag }}</span>
                </div>
              </td>
              <td class="upper muted">{{ doc.source_type }}</td>
              <td class="right num wide-only">{{ doc.page_count }}</td>
              <td class="right num">{{ doc.chunk_count }}</td>
              <td class="right num nowrap wide-only">{{ formatSize(doc.size_bytes) }}</td>
              <td class="num nowrap">{{ formatDate(doc.uploaded_at) }}</td>
              <td>
                <span :class="['badge', doc.status === 'ready' ? 'badge-green' : 'badge-amber']">
                  {{ doc.status }}
                </span>
              </td>
              <td>
                <div class="row actions">
                  <button class="btn btn-sm" @click="showSummary(doc)">Summary</button>
                  <button
                    class="btn btn-sm"
                    @click="router.push({ path: '/audit', query: { doc: doc.id } })"
                  >
                    Audit
                  </button>
                  <button class="btn btn-sm btn-ghost btn-danger" @click="remove(doc)">
                    Delete
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <section v-if="summaryFor" class="card card-pad section">
      <div class="row">
        <h2>Summary · {{ summaryFor.title }}</h2>
        <span class="spacer"></span>
        <button class="btn btn-ghost btn-sm" @click="summaryFor = null">Close</button>
      </div>
      <p v-if="summaryLoading" class="muted">Reading the document and checking every quote…</p>
      <p v-else-if="summaryError" class="alert alert-error">{{ summaryError }}</p>
      <template v-else-if="summary">
        <p>{{ summary.summary }}</p>
        <p class="section-title">Key findings</p>
        <FactList :facts="summary.key_findings" empty="No findings could be verified." />
      </template>
    </section>
  </div>
</template>

<style scoped>
.metrics {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.metric {
  padding: 14px 16px;
  text-decoration: none;
}

.metric.link:hover {
  border-color: var(--border-strong);
}

.value {
  margin-top: 4px;
  font-size: 22px;
  font-weight: 600;
}

.toolbar {
  display: flex;
  gap: 8px;
  padding: 12px;
  border-bottom: 1px solid var(--border);
}

.search {
  max-width: 340px;
}

.type {
  width: 140px;
}

.inset {
  margin: 12px;
}

.doc-title {
  display: inline-block;
  min-width: 180px;
  font-weight: 500;
  word-break: break-word;
  text-decoration: none;
}

.doc-title:hover {
  text-decoration: underline;
}

.tags {
  margin-top: 4px;
  gap: 4px;
}

.right {
  text-align: right;
}

.upper {
  text-transform: uppercase;
  font-size: 12px;
}

.nowrap {
  white-space: nowrap;
}

.actions {
  flex-wrap: nowrap;
  justify-content: flex-end;
  gap: 4px;
}

@media (max-width: 1100px) {
  .wide-only {
    display: none;
  }
}

@media (max-width: 860px) {
  .metrics {
    grid-template-columns: repeat(2, 1fr);
  }

  .toolbar {
    flex-direction: column;
  }

  .search,
  .type {
    max-width: none;
    width: 100%;
  }
}
</style>
