<script setup>
import { ref } from 'vue'
import { askQuestion, askWithBridge } from '@/services/researchService'
import SourcePicker from '@/components/SourcePicker.vue'
import CitedText from '@/components/CitedText.vue'
import OpinionList from '@/components/OpinionList.vue'
import EmptyState from '@/components/EmptyState.vue'

// Q&A with verified citations, plus feature 8: the External Research Bridge.
const REFUSALS = {
  no_relevant_sources: 'None of your sources mention this.',
  insufficient_evidence: 'Your sources do not contain enough to answer this.',
  unverified_citations:
    'The AI gave quotes that could not be found in your sources, so we hid them.',
  model_error: 'The AI could not answer. Check that your DeepSeek key is set in .env.',
}

const selected = ref([])
const question = ref('')
const useBridge = ref(false)
const loading = ref(false)
const error = ref('')
const result = ref(null)

async function ask() {
  if (!question.value.trim()) return
  loading.value = true
  error.value = ''
  result.value = null
  try {
    result.value = useBridge.value
      ? await askWithBridge(question.value, selected.value)
      : await askQuestion(question.value, selected.value)
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1>Ask your sources</h1>
        <p>
          Every sentence in the answer points to an exact quote. Turn on the research bridge to
          check for gaps against approved outside sources.
        </p>
      </div>
    </div>

    <div class="split">
      <aside class="card card-pad"><SourcePicker v-model="selected" /></aside>

      <div class="stack">
        <form class="card card-pad stack" @submit.prevent="ask">
          <div class="field">
            <label for="q">Question</label>
            <textarea
              id="q"
              v-model="question"
              class="textarea short"
              placeholder="Do night shifts raise medication error rates among nurses?"
            ></textarea>
          </div>
          <div class="row">
            <label class="check">
              <input v-model="useBridge" type="checkbox" />
              Research bridge: let the AI look for gaps in approved outside sources (Wikipedia)
            </label>
            <span class="spacer"></span>
            <button class="btn btn-primary" :disabled="loading || !question.trim()">
              {{ loading ? 'Searching…' : 'Ask' }}
            </button>
          </div>
        </form>

        <p v-if="error" class="alert alert-error">{{ error }}</p>
        <p v-if="loading" class="muted">Finding passages and checking every quote…</p>

        <EmptyState
          v-if="!result && !loading && !error"
          title="Ask a research question"
          text="Answers only use your sources. If they do not cover the question, SourceTrack says so instead of guessing."
        />

        <template v-if="result">
          <section class="card card-pad section">
            <div class="row">
              <p class="section-title">From your sources</p>
              <span class="spacer"></span>
              <span :class="['badge', result.supported ? 'badge-green' : 'badge-amber']">
                {{ result.supported ? 'Supported' : 'Not supported' }}
              </span>
            </div>
            <CitedText
              v-if="result.supported"
              :text="result.answer"
              :citations="result.citations"
            />
            <p v-else class="alert alert-warn">
              {{ REFUSALS[result.refusal_reason] || 'Your sources do not answer this question.' }}
            </p>
          </section>

          <section v-if="'gap' in result" class="card card-pad section">
            <div class="row">
              <p class="section-title">Research bridge</p>
              <span class="spacer"></span>
              <span :class="['badge', result.gap ? 'badge-amber' : 'badge-green']">
                {{ result.gap ? 'Gap found' : 'No gap' }}
              </span>
            </div>
            <p v-if="result.gap_description">{{ result.gap_description }}</p>
            <OpinionList
              v-if="result.supplementary_summary"
              :opinions="[result.supplementary_summary]"
            />
            <div v-for="item in result.references" :key="item.url" class="reference">
              <div class="row">
                <a :href="item.url" target="_blank" rel="noopener" class="ref-title">
                  {{ item.title }}
                </a>
                <span class="badge">Outside source · not in your library</span>
              </div>
              <p class="muted extract">{{ item.extract }}</p>
            </div>
            <p v-if="result.tool_calls.length" class="muted small">
              Tools the AI called: {{ result.tool_calls.join(', ') }}
            </p>
            <p v-else class="muted small">The AI decided no outside search was needed.</p>
          </section>
        </template>
      </div>
    </div>
  </div>
</template>

<style scoped>
.short {
  min-height: 72px;
}

.check {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-2);
}

.check input {
  accent-color: var(--accent);
}

.reference {
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
}

.ref-title {
  font-weight: 500;
}

.extract {
  display: -webkit-box;
  -webkit-line-clamp: 3;
  line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
