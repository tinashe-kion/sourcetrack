<script setup>
import { ref } from 'vue'
import { reviewDraft } from '@/services/researchService'
import SourcePicker from '@/components/SourcePicker.vue'
import FactList from '@/components/FactList.vue'
import OpinionList from '@/components/OpinionList.vue'
import CitationChip from '@/components/CitationChip.vue'
import EmptyState from '@/components/EmptyState.vue'

// Feature 1: Seminar lecturer and critical reviewer mode.
const ISSUES = {
  weak_evidence: 'Weak evidence',
  unsupported_leap: 'Unsupported leap',
  missing_counterargument: 'Missing counterargument',
  overclaim: 'Overclaim',
  other: 'Other',
}
const SEVERITY = { high: 'badge-red', medium: 'badge-amber', low: 'badge' }
const VERDICT = { strong: 'badge-green', mixed: 'badge-amber', weak: 'badge-red' }

const selected = ref([])
const mode = ref('lecturer')
const draft = ref('')
const loading = ref(false)
const error = ref('')
const result = ref(null)

async function run() {
  loading.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await reviewDraft(draft.value, mode.value, selected.value)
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
        <h1>Lecturer review</h1>
        <p>
          Paste your notes, hypothesis or draft argument. A demanding reviewer checks it against
          your sources. What the sources say and what the reviewer thinks are kept apart.
        </p>
      </div>
    </div>

    <div class="split">
      <aside class="card card-pad"><SourcePicker v-model="selected" /></aside>
      <div class="stack">
        <form class="card card-pad stack" @submit.prevent="run">
          <div class="field">
            <label for="draft">Your draft</label>
            <textarea
              id="draft"
              v-model="draft"
              class="textarea"
              rows="7"
              placeholder="Night shifts clearly cause more medication errors, so hospitals should ban 12-hour night shifts. The Durban study proves this."
            ></textarea>
          </div>
          <div class="row">
            <select v-model="mode" class="select mode">
              <option value="lecturer">Seminar lecturer</option>
              <option value="reviewer">Journal reviewer</option>
            </select>
            <span class="spacer"></span>
            <button class="btn btn-primary" :disabled="loading || !draft.trim()">
              {{ loading ? 'Reviewing…' : 'Review my draft' }}
            </button>
          </div>
        </form>

        <p v-if="error" class="alert alert-error">{{ error }}</p>
        <p v-if="loading" class="muted">Checking each claim against your sources…</p>
        <EmptyState
          v-if="!result && !loading && !error"
          title="Nothing reviewed yet"
          text="Expect honest feedback: weak evidence, unsupported leaps and missing counterarguments are all flagged."
        />

        <template v-if="result">
          <section class="card card-pad row">
            <h2>Verdict</h2>
            <span :class="['badge', VERDICT[result.verdict]]">{{ result.verdict }}</span>
          </section>

          <div class="columns">
            <section class="card card-pad section">
              <p class="section-title">What your sources say</p>
              <FactList :facts="result.facts" empty="No relevant facts were found." />
            </section>

            <section class="card card-pad section">
              <p class="section-title">Critique · reviewer opinion</p>
              <p v-if="!result.critiques.length" class="muted">No problems flagged.</p>
              <div v-for="(c, i) in result.critiques" :key="i" class="critique">
                <div class="row">
                  <span :class="['badge', SEVERITY[c.severity]]">{{ c.severity }}</span>
                  <strong>{{ ISSUES[c.issue_type] || c.issue_type }}</strong>
                </div>
                <p v-if="c.excerpt" class="excerpt">“{{ c.excerpt }}”</p>
                <p>{{ c.comment }}</p>
                <p v-if="c.citations.length" class="small muted">
                  Grounds:
                  <CitationChip v-for="cit in c.citations" :key="cit.marker" :citation="cit" />
                </p>
              </div>
            </section>
          </div>

          <OpinionList :opinions="result.opinions" />
          <p v-if="result.dropped_facts" class="muted small num">
            {{ result.dropped_facts }} claim(s) were hidden because their quotes were not in the
            sources.
          </p>
        </template>
      </div>
    </div>
  </div>
</template>

<style scoped>
.mode {
  width: 200px;
}

.columns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  align-items: start;
}

.critique {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-left: 3px solid #f59e0b;
  border-radius: var(--radius);
}

.excerpt {
  color: var(--text-2);
  font-style: italic;
}

@media (max-width: 1100px) {
  .columns {
    grid-template-columns: 1fr;
  }
}
</style>
