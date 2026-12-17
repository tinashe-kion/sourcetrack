<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { getDocument } from '@/services/documentService'
import { formatDate, formatSize } from '@/utils/labels'

// The full document, with the cited passage highlighted (opened from the citation inspector).
const route = useRoute()
const doc = ref(null)
const loading = ref(true)
const error = ref('')
const markEl = ref(null)

const start = computed(() => Number(route.query.start ?? -1))
const end = computed(() => Number(route.query.end ?? -1))
const hasHighlight = computed(() => start.value >= 0 && end.value > start.value)

const parts = computed(() => {
  const text = doc.value?.full_text || ''
  if (!hasHighlight.value) return { before: text, quote: '', after: '' }
  return {
    before: text.slice(0, start.value),
    quote: text.slice(start.value, end.value),
    after: text.slice(end.value),
  }
})

onMounted(async () => {
  try {
    doc.value = await getDocument(route.params.id)
    await nextTick()
    markEl.value?.scrollIntoView({ block: 'center' })
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="page">
    <RouterLink to="/" class="muted small back">← All sources</RouterLink>
    <p v-if="loading" class="muted">Loading document…</p>
    <p v-else-if="error" class="alert alert-error">{{ error }}</p>
    <template v-else>
      <div class="page-head">
        <div>
          <h1>{{ doc.title }}</h1>
          <p class="num">
            {{ doc.source_type.toUpperCase() }} · {{ doc.page_count }}
            {{ doc.page_count === 1 ? 'page' : 'pages' }} · {{ doc.chunk_count }} passages ·
            {{ formatSize(doc.size_bytes) }} · uploaded
            {{ formatDate(doc.uploaded_at) }}
          </p>
        </div>
        <RouterLink :to="{ path: '/audit', query: { doc: doc.id } }" class="btn">
          Audit this source
        </RouterLink>
      </div>
      <p v-if="hasHighlight" class="alert">
        The highlighted passage is the one you clicked (characters
        <span class="num">{{ start }}–{{ end }}</span
        >).
      </p>
      <article class="card card-pad text">
        <span v-text="parts.before"></span>
        <mark v-if="parts.quote" ref="markEl" v-text="parts.quote"></mark>
        <span v-text="parts.after"></span>
      </article>
    </template>
  </div>
</template>

<style scoped>
.back {
  text-decoration: none;
}

.text {
  white-space: pre-wrap;
  line-height: 1.75;
  max-width: 760px;
}

mark {
  background: #fef08a;
  padding: 2px 0;
}

.btn {
  text-decoration: none;
}
</style>
