<script setup>
import { ref } from 'vue'
import { compareSources } from '@/services/researchService'
import SourcePicker from '@/components/SourcePicker.vue'
import FactList from '@/components/FactList.vue'
import OpinionList from '@/components/OpinionList.vue'
import EmptyState from '@/components/EmptyState.vue'

// Feature 3: Contradiction and consensus matrix.
const SECTIONS = [
  { key: 'agreements', title: 'Agreements', badge: 'badge-green' },
  { key: 'contradictions', title: 'Contradictions', badge: 'badge-red' },
  { key: 'method_differences', title: 'Method differences', badge: 'badge-blue' },
  { key: 'changes_over_time', title: 'Changes over time', badge: 'badge' },
]

const selected = ref([])
const topic = ref('')
const loading = ref(false)
const error = ref('')
const result = ref(null)

async function run() {
  loading.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await compareSources(topic.value, selected.value)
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
        <h1>Consensus matrix</h1>
        <p>
          Where your sources agree, where they directly contradict each other, and how their methods
          and conclusions have shifted over time.
        </p>
      </div>
    </div>

    <div class="split">
      <aside class="card card-pad"><SourcePicker v-model="selected" /></aside>
      <div class="stack">
        <form class="card card-pad row" @submit.prevent="run">
          <input
            v-model="topic"
            class="input grow"
            placeholder="Effect of night shifts on nurse error rates"
          />
          <button class="btn btn-primary" :disabled="loading || !topic.trim()">
            {{ loading ? 'Comparing…' : 'Compare' }}
          </button>
        </form>

        <p v-if="error" class="alert alert-error">{{ error }}</p>
        <p v-if="loading" class="muted">Reading each source separately and lining them up…</p>
        <EmptyState
          v-if="!result && !loading && !error"
          title="Compare two or more sources"
          text="Tick the sources on the left (or leave all) and enter a topic they all touch on."
        />

        <template v-if="result">
          <div class="matrix">
            <section v-for="s in SECTIONS" :key="s.key" class="card card-pad section">
              <div class="row">
                <h3>{{ s.title }}</h3>
                <span :class="['badge', 'num', s.badge]">{{ result[s.key].length }}</span>
              </div>
              <FactList :facts="result[s.key]" empty="Nothing found." />
            </section>
          </div>
          <OpinionList :opinions="result.opinions" />
          <p v-if="result.dropped_facts" class="muted small num">
            {{ result.dropped_facts }} point(s) were hidden because their quotes could not be found
            in the sources.
          </p>
        </template>
      </div>
    </div>
  </div>
</template>

<style scoped>
.grow {
  flex: 1;
  min-width: 200px;
}

.matrix {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

@media (max-width: 1100px) {
  .matrix {
    grid-template-columns: 1fr;
  }
}
</style>
