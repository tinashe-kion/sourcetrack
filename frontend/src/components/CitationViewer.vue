<script setup>
import { ref, computed } from 'vue'
import { askQuestion } from '@/services/queryService'

const props = defineProps({
  sources: {
    type: Array,
    default: () => [],
  },
})

const question = ref('')
const isQuerying = ref(false)
const queryError = ref('')
const result = ref(null)
const activeCitationId = ref(null)

// Splits answer text into plain text segments and clickable [1], [2] citation tokens
const answerSegments = computed(() => {
  if (!result.value?.answer) return []
  const parts = result.value.answer.split(/(\[\d+\])/g)
  return parts.map((part) => {
    const match = part.match(/^\[(\d+)\]$/)
    if (match) {
      const index = Number(match[1])
      const citation = result.value.citations.find((c) => c.index === index)
      return { type: 'citation', text: part, index, citation }
    }
    return { type: 'text', text: part }
  })
})

const activeCitation = computed(() => {
  if (!result.value?.citations?.length) return null
  return (
    result.value.citations.find((c) => c.id === activeCitationId.value) || result.value.citations[0]
  )
})

// Splits full_context around the exact snippet so <mark> highlights only the cited phrase
const highlightedParagraph = computed(() => {
  const cit = activeCitation.value
  if (!cit) return null
  const pos = cit.full_context.indexOf(cit.snippet)
  if (pos === -1) {
    return { before: '', match: cit.snippet, after: '' }
  }
  return {
    before: cit.full_context.slice(0, pos),
    match: cit.snippet,
    after: cit.full_context.slice(pos + cit.snippet.length),
  }
})

async function handleAsk() {
  if (!question.value.trim()) return
  isQuerying.value = true
  queryError.value = ''
  try {
    const response = await askQuestion(question.value, props.sources)
    result.value = response
    activeCitationId.value = response.citations[0]?.id || null
  } catch (err) {
    queryError.value = err.message || 'Failed to fetch answer from backend.'
  } finally {
    isQuerying.value = false
  }
}

function selectCitation(citation) {
  if (citation) {
    activeCitationId.value = citation.id
  }
}
</script>

<template>
  <section class="citation-workspace">
    <h2>Ask & Verify Citations</h2>

    <!-- Question Input Form -->
    <form class="query-bar" @submit.prevent="handleAsk">
      <input
        v-model="question"
        type="text"
        placeholder="Ask a question about your uploaded sources..."
        class="query-input"
        :disabled="isQuerying"
      />
      <button type="submit" class="ask-btn" :disabled="isQuerying || !question.trim()">
        {{ isQuerying ? 'Analyzing...' : 'Ask AI' }}
      </button>
    </form>

    <p v-if="queryError" class="error-banner">{{ queryError }}</p>

    <!-- Two-Column Answer + Highlighted Source Inspector -->
    <div v-if="result" class="results-grid">
      <!-- Left: AI Answer with Clickable Inline Citations -->
      <div class="answer-panel">
        <h3>AI Answer</h3>
        <p class="answer-text">
          <template v-for="(seg, idx) in answerSegments" :key="idx">
            <button
              v-if="seg.type === 'citation'"
              type="button"
              :class="['citation-pill', { active: activeCitation?.id === seg.citation?.id }]"
              :title="seg.citation ? `View source: ${seg.citation.source_title}` : ''"
              @click="selectCitation(seg.citation)"
            >
              {{ seg.text }}
            </button>
            <span v-else>{{ seg.text }}</span>
          </template>
        </p>

        <div class="citation-chips">
          <button
            v-for="cit in result.citations"
            :key="cit.id"
            type="button"
            :class="['source-chip', { active: activeCitation?.id === cit.id }]"
            @click="selectCitation(cit)"
          >
            <strong>[{{ cit.index }}]</strong> {{ cit.source_title }}
          </button>
        </div>
      </div>

      <!-- Right: Highlighted Source Snippet Panel -->
      <div v-if="activeCitation" class="source-panel">
        <div class="source-header">
          <div>
            <span class="cit-badge">Citation [{{ activeCitation.index }}]</span>
            <h3>{{ activeCitation.source_title }}</h3>
          </div>
          <span class="location-tag">{{ activeCitation.location }}</span>
        </div>

        <div class="passage-box">
          <p class="passage-text">
            {{ highlightedParagraph.before
            }}<mark class="highlight">{{ highlightedParagraph.match }}</mark
            >{{ highlightedParagraph.after }}
          </p>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.citation-workspace {
  margin-top: 2.5rem;
  padding-top: 2rem;
  border-top: 1px solid #e5e7eb;
}
.query-bar {
  display: flex;
  gap: 0.75rem;
  margin-bottom: 1.5rem;
}
.query-input {
  flex: 1;
  padding: 0.65rem 0.9rem;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  font-size: 0.95rem;
}
.ask-btn {
  padding: 0.65rem 1.25rem;
  background: #2563eb;
  color: #ffffff;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
}
.ask-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.error-banner {
  color: #dc2626;
  font-size: 0.875rem;
  margin-bottom: 1rem;
}
.results-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.5rem;
}
@media (max-width: 768px) {
  .results-grid {
    grid-template-columns: 1fr;
  }
}
.answer-panel,
.source-panel {
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  padding: 1.25rem;
  background: #ffffff;
}
.answer-panel h3,
.source-panel h3 {
  margin: 0 0 0.75rem;
  font-size: 1.05rem;
}
.answer-text {
  line-height: 1.7;
  color: #1f2937;
  margin: 0 0 1.25rem;
}
.citation-pill {
  display: inline-block;
  margin: 0 0.15rem;
  padding: 0.05rem 0.4rem;
  font-size: 0.8rem;
  font-weight: 700;
  color: #1d4ed8;
  background: #dbeafe;
  border: 1px solid #93c5fd;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.citation-pill:hover,
.citation-pill.active {
  background: #2563eb;
  color: #ffffff;
  border-color: #2563eb;
}
.citation-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.source-chip {
  padding: 0.35rem 0.65rem;
  font-size: 0.8rem;
  background: #f3f4f6;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  cursor: pointer;
}
.source-chip.active {
  background: #eff6ff;
  border-color: #2563eb;
  color: #1d4ed8;
}
.source-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 0.75rem;
}
.cit-badge {
  display: inline-block;
  font-size: 0.75rem;
  font-weight: 700;
  color: #92400e;
  background: #fef3c7;
  padding: 0.15rem 0.5rem;
  border-radius: 4px;
  margin-bottom: 0.35rem;
}
.location-tag {
  font-size: 0.8rem;
  color: #6b7280;
  background: #f3f4f6;
  padding: 0.25rem 0.55rem;
  border-radius: 6px;
}
.passage-box {
  background: #f8fafc;
  border-left: 3px solid #f59e0b;
  padding: 1rem;
  border-radius: 6px;
}
.passage-text {
  margin: 0;
  line-height: 1.65;
  color: #334155;
  font-size: 0.92rem;
}
.highlight {
  background-color: #fef08a;
  color: #111827;
  padding: 0.1rem 0.2rem;
  border-radius: 3px;
  font-weight: 500;
}
</style>
