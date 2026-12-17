<script setup>
import { computed, ref } from 'vue'
import { useLibrary } from '@/stores/library'
import { buildGraph } from '@/services/researchService'
import SourcePicker from '@/components/SourcePicker.vue'
import CitationChip from '@/components/CitationChip.vue'
import EmptyState from '@/components/EmptyState.vue'

// Feature 10: Claim-to-evidence traceability graph.
const STRENGTH = {
  strong: { text: 'Strong · several sources', badge: 'badge-green' },
  weak: { text: 'Weak chain', badge: 'badge-amber' },
  contested: { text: 'Contested', badge: 'badge-red' },
}
const ROW = 56

const library = useLibrary()
const selected = ref([])
const question = ref('')
const loading = ref(false)
const error = ref('')
const result = ref(null)

function short(text, size) {
  return text.length > size ? text.slice(0, size - 1) + '…' : text
}

// Positions for the simple two-column picture: conclusions left, documents right.
const picture = computed(() => {
  if (!result.value) return null
  const { conclusions, documents } = result.value
  const rows = Math.max(conclusions.length, documents.length, 1)
  const height = rows * ROW + 8
  const yOf = (index, count) => (height - count * ROW) / 2 + index * ROW + ROW / 2
  const docY = {}
  documents.forEach((d, i) => (docY[d.id] = yOf(i, documents.length)))
  const lines = []
  conclusions.forEach((c, i) => {
    const y = yOf(i, conclusions.length)
    const counts = {}
    for (const cit of c.supporting) counts[`s${cit.doc_id}`] = (counts[`s${cit.doc_id}`] || 0) + 1
    for (const cit of c.conflicting) counts[`c${cit.doc_id}`] = (counts[`c${cit.doc_id}`] || 0) + 1
    for (const [key, count] of Object.entries(counts)) {
      const docId = Number(key.slice(1))
      lines.push({ y1: y, y2: docY[docId], conflict: key[0] === 'c', width: 1 + count })
    }
  })
  return {
    height,
    lines,
    left: conclusions.map((c, i) => ({ ...c, y: yOf(i, conclusions.length) })),
    right: documents.map((d) => ({ ...d, y: docY[d.id] })),
  }
})

function byDocument(citations) {
  const groups = {}
  for (const c of citations) (groups[c.doc_id] ||= []).push(c)
  return Object.entries(groups).map(([docId, items]) => ({ docId: Number(docId), items }))
}

async function run() {
  loading.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await buildGraph(question.value, selected.value)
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
        <h1>Evidence graph</h1>
        <p>
          How each conclusion connects to passages and documents. Conclusions that rest on a single
          source are flagged as bottlenecks.
        </p>
      </div>
    </div>

    <div class="split">
      <aside class="card card-pad"><SourcePicker v-model="selected" /></aside>
      <div class="stack">
        <form class="card card-pad row" @submit.prevent="run">
          <input
            v-model="question"
            class="input grow"
            placeholder="Should hospitals cap nursing shifts at 8 hours?"
          />
          <button class="btn btn-primary" :disabled="loading || !question.trim()">
            {{ loading ? 'Mapping…' : 'Build graph' }}
          </button>
        </form>

        <p v-if="error" class="alert alert-error">{{ error }}</p>
        <p v-if="loading" class="muted">Tracing each conclusion back to its passages…</p>
        <EmptyState
          v-if="!result && !loading && !error"
          title="Map your evidence"
          text="Ask a question that needs several sources. You will see which conclusions are well supported and which hang on one document."
        />

        <template v-if="result">
          <EmptyState
            v-if="!result.conclusions.length"
            title="No traceable conclusions"
            text="None of the AI's conclusions could be checked against your sources. Try a narrower question."
          />

          <section v-else class="card card-pad section">
            <div class="row legend small muted">
              <span><i class="swatch support"></i> supports</span>
              <span><i class="swatch conflict"></i> conflicts</span>
              <span>thicker line = more passages</span>
            </div>
            <svg :viewBox="`0 0 640 ${picture.height}`" class="graph" role="img">
              <line
                v-for="(line, i) in picture.lines"
                :key="i"
                x1="250"
                :y1="line.y1"
                x2="390"
                :y2="line.y2"
                :stroke="line.conflict ? '#b91c1c' : '#047857'"
                :stroke-width="line.width"
                :stroke-dasharray="line.conflict ? '5 4' : ''"
              />
              <g v-for="c in picture.left" :key="'c' + c.id">
                <rect
                  x="1"
                  :y="c.y - 20"
                  width="249"
                  height="40"
                  rx="5"
                  fill="#fff"
                  :stroke="c.bottleneck ? '#f59e0b' : '#d4d4d8'"
                />
                <text x="12" :y="c.y + 4" font-size="12" fill="#18181b">
                  C{{ c.id }} · {{ short(c.statement, 32) }}
                </text>
              </g>
              <g v-for="d in picture.right" :key="'d' + d.id">
                <rect
                  x="390"
                  :y="d.y - 20"
                  width="249"
                  height="40"
                  rx="5"
                  fill="#f4f4f5"
                  stroke="#d4d4d8"
                />
                <text x="402" :y="d.y + 4" font-size="12" fill="#18181b">
                  {{ short(d.title, 34) }}
                </text>
              </g>
            </svg>
          </section>

          <section v-for="c in result.conclusions" :key="c.id" class="card card-pad section">
            <div class="row">
              <span class="muted num">C{{ c.id }}</span>
              <h3 class="grow">{{ c.statement }}</h3>
              <span :class="['badge', STRENGTH[c.strength].badge]">{{
                STRENGTH[c.strength].text
              }}</span>
            </div>
            <p v-if="c.bottleneck" class="alert alert-warn small">
              Single-source bottleneck: all support comes from one document.
            </p>
            <div v-for="group in byDocument(c.supporting)" :key="'s' + group.docId" class="link">
              <span class="badge badge-green">supports</span>
              <span>{{ library.titleOf(group.docId) }}</span>
              <CitationChip v-for="cit in group.items" :key="cit.marker" :citation="cit" />
            </div>
            <div v-for="group in byDocument(c.conflicting)" :key="'c' + group.docId" class="link">
              <span class="badge badge-red">conflicts</span>
              <span>{{ library.titleOf(group.docId) }}</span>
              <CitationChip v-for="cit in group.items" :key="cit.marker" :citation="cit" />
            </div>
          </section>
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

.graph {
  width: 100%;
  height: auto;
  font-family: inherit;
}

.legend {
  gap: 16px;
}

.swatch {
  display: inline-block;
  width: 16px;
  height: 0;
  margin-right: 4px;
  vertical-align: middle;
  border-top: 2px solid #047857;
}

.swatch.conflict {
  border-top: 2px dashed #b91c1c;
}

.link {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
</style>
