<script setup>
import { ref } from 'vue'
import { explainLevels } from '@/services/researchService'
import SourcePicker from '@/components/SourcePicker.vue'
import CitedText from '@/components/CitedText.vue'
import EmptyState from '@/components/EmptyState.vue'

// Feature 9: the same finding for three audiences, all sharing one list of checked citations.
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
    result.value = await explainLevels(topic.value, selected.value)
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
        <h1>Explain at 3 levels</h1>
        <p>
          One finding written for an executive, a domain peer and a general reader. The citations
          stay the same at every level, so nothing gets lost in simplification.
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
            placeholder="How shift length affects medication errors"
          />
          <button class="btn btn-primary" :disabled="loading || !topic.trim()">
            {{ loading ? 'Writing…' : 'Explain' }}
          </button>
        </form>

        <p v-if="error" class="alert alert-error">{{ error }}</p>
        <p v-if="loading" class="muted">Writing three versions and checking the quotes…</p>
        <EmptyState
          v-if="!result && !loading && !error"
          title="Pick a finding to explain"
          text="Useful before a meeting, a lecture or a report for non-specialists."
        />

        <div v-if="result" class="levels">
          <section v-for="level in result.levels" :key="level.level" class="card card-pad section">
            <p class="section-title">{{ level.title }}</p>
            <CitedText :text="level.text" :citations="result.citations" />
          </section>
          <p v-if="!result.levels.length" class="muted">The AI did not return any levels.</p>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.grow {
  flex: 1;
  min-width: 200px;
}

.levels {
  display: grid;
  gap: 12px;
}
</style>
