<script setup>
import { ref, onMounted } from 'vue'
import SourceUploader from '@/components/SourceUploader.vue'
import CitationViewer from '@/components/CitationViewer.vue'
import { fetchSources } from '@/services/sourceService'

const sources = ref([])
const isLoading = ref(true)
const loadError = ref('')

onMounted(async () => {
  try {
    sources.value = await fetchSources()
  } catch (err) {
    loadError.value = err.message || 'Failed to load sources.'
  } finally {
    isLoading.value = false
  }
})

function handleSourceAdded(newSource) {
  loadError.value = ''
  sources.value = [newSource, ...sources.value]
}
</script>

<template>
  <div>
    <div class="workspace-grid">
      <div>
        <h2>Add Sources</h2>
        <SourceUploader @source-added="handleSourceAdded" />
      </div>

      <div>
        <h2>Uploaded Sources ({{ sources.length }})</h2>
        <p v-if="isLoading" class="muted">Loading sources...</p>
        <p v-else-if="loadError" class="error-banner">{{ loadError }}</p>
        <p v-else-if="!sources.length" class="muted">
          No sources uploaded yet. Add a document or note on the left.
        </p>

        <ul v-else class="source-list">
          <li v-for="src in sources" :key="src.id" class="source-item">
            <div>
              <strong>{{ src.title }}</strong>
              <span class="meta">
                {{ src.source_type.toUpperCase() }} • {{ src.chunk_count }} chunks
              </span>
            </div>
            <span class="badge">{{ src.status }}</span>
          </li>
        </ul>
      </div>
    </div>

    <CitationViewer :sources="sources" />
  </div>
</template>

<style scoped>
.workspace-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 2rem;
}
@media (max-width: 768px) {
  .workspace-grid {
    grid-template-columns: 1fr;
  }
}
.source-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}
.source-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.85rem 1rem;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  background: #f9fafb;
}
.meta {
  display: block;
  font-size: 0.8rem;
  color: #6b7280;
  margin-top: 0.2rem;
}
.badge {
  font-size: 0.75rem;
  font-weight: 600;
  padding: 0.2rem 0.6rem;
  border-radius: 999px;
  background: #dcfce7;
  color: #166534;
}
.muted {
  color: #6b7280;
}
.error-banner {
  color: #dc2626;
  font-size: 0.875rem;
}
</style>
