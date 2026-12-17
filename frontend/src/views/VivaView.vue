<script setup>
import { computed, ref } from 'vue'
import { vivaTurn } from '@/services/researchService'
import SourcePicker from '@/components/SourcePicker.vue'
import FactList from '@/components/FactList.vue'
import OpinionList from '@/components/OpinionList.vue'
import EmptyState from '@/components/EmptyState.vue'

// Feature 5: Socratic viva. The whole conversation lives here; the server only sees the last turns.
const selected = ref([])
const topic = ref('')
const answer = ref('')
const turns = ref([]) // { role: 'examiner' | 'student', text, feedback? }
const loading = ref(false)
const error = ref('')

const started = computed(() => turns.value.length > 0)
const scores = computed(() =>
  turns.value.filter((t) => t.feedback?.score != null).map((t) => t.feedback.score),
)
const average = computed(() =>
  scores.value.length
    ? (scores.value.reduce((a, b) => a + b, 0) / scores.value.length).toFixed(1)
    : '–',
)

async function nextTurn() {
  loading.value = true
  error.value = ''
  try {
    const history = turns.value.map((t) => ({ role: t.role, text: t.text }))
    const result = await vivaTurn(topic.value, history, selected.value)
    const last = turns.value[turns.value.length - 1]
    if (last?.role === 'student') last.feedback = result
    turns.value.push({ role: 'examiner', text: result.next_question })
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

function start() {
  turns.value = []
  nextTurn()
}

function submitAnswer() {
  if (!answer.value.trim()) return
  turns.value.push({ role: 'student', text: answer.value.trim() })
  answer.value = ''
  nextTurn()
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1>Viva simulator</h1>
        <p>
          An examiner questions you on your sources, scores each answer from 0 to 5 and pushes on
          the weakest part of your explanation.
        </p>
      </div>
      <div v-if="started" class="card score">
        <p class="muted small">Average score</p>
        <p class="num value">{{ average }} <span class="muted small">/ 5</span></p>
      </div>
    </div>

    <div class="split">
      <aside class="card card-pad"><SourcePicker v-model="selected" /></aside>
      <div class="stack">
        <form class="card card-pad row" @submit.prevent="start">
          <input
            v-model="topic"
            class="input grow"
            placeholder="Why do studies on night-shift errors disagree?"
          />
          <button
            class="btn"
            :class="{ 'btn-primary': !started }"
            :disabled="loading || !topic.trim()"
          >
            {{ started ? 'Restart viva' : 'Start viva' }}
          </button>
        </form>

        <p v-if="error" class="alert alert-error">{{ error }}</p>
        <EmptyState
          v-if="!started && !loading"
          title="Ready when you are"
          text="Pick a topic from your sources. Answer in your own words; the examiner checks every answer against the evidence."
        />

        <div v-for="(turn, i) in turns" :key="i" :class="['turn', turn.role]">
          <p class="section-title">{{ turn.role === 'examiner' ? 'Examiner' : 'You' }}</p>
          <p>{{ turn.text }}</p>
          <div v-if="turn.feedback" class="feedback stack">
            <div class="row">
              <span class="muted small">Score</span>
              <span class="badge num">{{ turn.feedback.score ?? '–' }} / 5</span>
            </div>
            <FactList :facts="turn.feedback.facts" empty="No source passages for this answer." />
            <OpinionList :opinions="turn.feedback.opinions" />
          </div>
        </div>

        <p v-if="loading" class="muted">The examiner is thinking…</p>

        <form v-if="started && !loading" class="card card-pad stack" @submit.prevent="submitAnswer">
          <textarea
            v-model="answer"
            class="textarea"
            rows="4"
            placeholder="The 2019 study only covered one hospital, so…"
          ></textarea>
          <div class="row">
            <span class="spacer"></span>
            <button class="btn btn-primary" :disabled="!answer.trim()">Submit answer</button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<style scoped>
.grow {
  flex: 1;
  min-width: 200px;
}

.score {
  padding: 10px 16px;
}

.value {
  font-size: 20px;
  font-weight: 600;
}

.turn {
  padding: 14px 16px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.turn.student {
  background: var(--subtle);
  margin-left: 32px;
}

.feedback {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
}
</style>
