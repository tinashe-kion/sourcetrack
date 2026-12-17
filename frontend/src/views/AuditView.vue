<script setup>
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import { useLibrary } from '@/stores/library'
import { auditDocument } from '@/services/researchService'
import FactList from '@/components/FactList.vue'
import OpinionList from '@/components/OpinionList.vue'
import EmptyState from '@/components/EmptyState.vue'

// Feature 6: Methodological and bias audit of one source.
const DIMENSIONS = {
  sample: 'Sample',
  recency: 'Data recency',
  scope: 'Scope limits',
  assumptions: 'Assumptions',
  framing: 'Framing and bias cues',
}
const RATING = {
  ok: { text: 'OK', badge: 'badge-green' },
  concern: { text: 'Concern', badge: 'badge-amber' },
  unknown: { text: 'Not stated', badge: 'badge' },
}
const RELIABILITY = { high: 'badge-green', medium: 'badge-amber', low: 'badge-red' }

const library = useLibrary()
const route = useRoute()
const documentId = ref(route.query.doc ? Number(route.query.doc) : '')
const loading = ref(false)
const error = ref('')
const result = ref(null)

async function run() {
  loading.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await auditDocument(documentId.value)
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

if (documentId.value) run()
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1>Method &amp; bias audit</h1>
        <p>
          How well does a source support its claims? Checks sample size, how recent the data is,
          scope, hidden assumptions and loaded framing.
        </p>
      </div>
    </div>

    <form class="card card-pad row" @submit.prevent="run">
      <select v-model="documentId" class="select grow">
        <option value="" disabled>Choose a source to audit</option>
        <option v-for="doc in library.documents" :key="doc.id" :value="doc.id">
          {{ doc.title }}
        </option>
      </select>
      <button class="btn btn-primary" :disabled="loading || !documentId">
        {{ loading ? 'Auditing…' : 'Run audit' }}
      </button>
    </form>

    <p v-if="error" class="alert alert-error">{{ error }}</p>
    <p v-if="loading" class="muted">Looking for method details in the source…</p>
    <EmptyState
      v-if="!result && !loading && !error"
      title="No audit yet"
      text="Pick a source above. The audit separates what the source says (facts with quotes) from the auditor's judgement."
    />

    <template v-if="result">
      <section class="card card-pad row">
        <div>
          <p class="muted small">Reliability brief</p>
          <h2>{{ result.title }}</h2>
        </div>
        <span class="spacer"></span>
        <span :class="['badge', RELIABILITY[result.reliability]]">
          {{ result.reliability }} reliability
        </span>
      </section>

      <OpinionList :opinions="result.opinions" />

      <section v-for="check in result.checks" :key="check.dimension" class="card card-pad section">
        <div class="row">
          <h3>{{ DIMENSIONS[check.dimension] }}</h3>
          <span :class="['badge', RATING[check.rating].badge]">{{
            RATING[check.rating].text
          }}</span>
        </div>
        <FactList :facts="check.facts" empty="The source says nothing about this." />
        <OpinionList :opinions="[check.assessment]" />
      </section>
    </template>
  </div>
</template>

<style scoped>
.grow {
  flex: 1;
  min-width: 200px;
}
</style>
