<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useLibrary } from '@/stores/library'
import { GROUNDING } from '@/utils/labels'

// Feature 4: Quote-in-Context inspector. Shows the cited words inside the text around them.
const CONTEXT_CHARS = 400

const library = useLibrary()
const router = useRouter()
const fullText = ref('')
const loading = ref(true)
const error = ref('')

const citation = computed(() => library.inspected.citation)
const grounding = computed(() => GROUNDING[library.inspected.grounding])

const context = computed(() => {
  const c = citation.value
  const text = fullText.value
  const start = Math.max(0, c.start_offset - CONTEXT_CHARS)
  const end = Math.min(text.length, c.end_offset + CONTEXT_CHARS)
  return {
    before: (start > 0 ? '…' : '') + text.slice(start, c.start_offset),
    quote: text.slice(c.start_offset, c.end_offset),
    after: text.slice(c.end_offset, end) + (end < text.length ? '…' : ''),
  }
})

async function load() {
  loading.value = true
  error.value = ''
  try {
    fullText.value = await library.fullText(citation.value.doc_id)
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

function openDocument() {
  const c = citation.value
  library.closeInspector()
  router.push({
    path: `/documents/${c.doc_id}`,
    query: { start: c.start_offset, end: c.end_offset },
  })
}

function onKey(event) {
  if (event.key === 'Escape') library.closeInspector()
}

watch(citation, load)
onMounted(() => {
  load()
  window.addEventListener('keydown', onKey)
})
onUnmounted(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <div class="backdrop" @click.self="library.closeInspector()">
    <aside class="drawer">
      <header class="drawer-head">
        <div>
          <p class="section-title">Citation [{{ citation.marker }}]</p>
          <h2>{{ library.titleOf(citation.doc_id) }}</h2>
        </div>
        <button class="btn btn-ghost btn-sm" @click="library.closeInspector()">Close</button>
      </header>

      <dl class="meta">
        <div>
          <dt>Location</dt>
          <dd class="num">{{ citation.page ? `Page ${citation.page}` : 'No page numbers' }}</dd>
        </div>
        <div>
          <dt>Characters</dt>
          <dd class="num">{{ citation.start_offset }}–{{ citation.end_offset }}</dd>
        </div>
        <div>
          <dt>Grounding</dt>
          <dd>
            <span v-if="grounding" :class="['badge', grounding.badge]">{{ grounding.text }}</span>
            <span v-else class="badge">Cited passage</span>
          </dd>
        </div>
      </dl>

      <div class="section">
        <p class="section-title">Exact quote</p>
        <blockquote>“{{ citation.quote }}”</blockquote>
      </div>

      <div class="section">
        <p class="section-title">In context</p>
        <p v-if="loading" class="muted">Loading the source text…</p>
        <p v-else-if="error" class="alert alert-error">{{ error }}</p>
        <p v-else class="context">
          <span v-text="context.before"></span>
          <mark v-text="context.quote"></mark>
          <span v-text="context.after"></span>
        </p>
      </div>

      <button class="btn" @click="openDocument">Open full document at this passage</button>
    </aside>
  </div>
</template>

<style scoped>
.backdrop {
  position: fixed;
  inset: 0;
  z-index: 30;
  background: rgba(24, 24, 27, 0.25);
  display: flex;
  justify-content: flex-end;
}

.drawer {
  width: min(480px, 100%);
  height: 100%;
  overflow-y: auto;
  padding: 20px;
  background: var(--surface);
  border-left: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.drawer-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.meta {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin: 0;
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
}

.meta dt {
  font-size: 11px;
  color: var(--text-3);
}

.meta dd {
  margin: 2px 0 0;
  font-weight: 500;
}

blockquote {
  margin: 0;
  padding-left: 12px;
  border-left: 3px solid var(--accent);
  font-weight: 500;
}

.context {
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--subtle);
  line-height: 1.7;
  white-space: pre-wrap;
  color: var(--text-2);
}

mark {
  background: #fef08a;
  color: var(--text);
  padding: 1px 0;
}
</style>
