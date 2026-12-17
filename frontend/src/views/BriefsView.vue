<script setup>
import { computed, onMounted, ref } from 'vue'
import { useLibrary } from '@/stores/library'
import { createBrief, deleteBrief, listBriefs, refreshBrief } from '@/services/briefService'
import { formatDate } from '@/utils/labels'
import SourcePicker from '@/components/SourcePicker.vue'
import FactList from '@/components/FactList.vue'
import EmptyState from '@/components/EmptyState.vue'

// Feature 7: Living research brief. Each refresh is a new saved version with a diff.
const DIFF_PARTS = [
  { key: 'new_support', title: 'New support', badge: 'badge-green' },
  { key: 'overturned', title: 'Overturned', badge: 'badge-red' },
  { key: 'new_caveats', title: 'New caveats', badge: 'badge-amber' },
  { key: 'dropped_support', title: 'No longer supported', badge: 'badge' },
  { key: 'resolved_caveats', title: 'Caveats resolved', badge: 'badge' },
]

const library = useLibrary()
const briefs = ref([])
const activeId = ref(null)
const versionIndex = ref(0)
const selected = ref([])
const question = ref('')
const loading = ref(true)
const working = ref(false)
const error = ref('')

const active = computed(() => briefs.value.find((b) => b.id === activeId.value) || null)
const version = computed(() => active.value?.versions[versionIndex.value] || null)

function choose(brief) {
  activeId.value = brief.id
  versionIndex.value = brief.versions.length - 1
  selected.value = [...brief.versions[brief.versions.length - 1].document_ids]
}

function replace(brief) {
  briefs.value = [brief, ...briefs.value.filter((b) => b.id !== brief.id)]
  choose(brief)
}

async function load() {
  loading.value = true
  try {
    briefs.value = await listBriefs()
    if (briefs.value.length) choose(briefs.value[0])
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function run(action) {
  working.value = true
  error.value = ''
  try {
    if (action === 'create') {
      replace(await createBrief(question.value, selected.value))
      question.value = ''
    } else {
      replace(await refreshBrief(activeId.value, selected.value))
    }
  } catch (err) {
    error.value = err.message
  } finally {
    working.value = false
  }
}

async function remove() {
  if (!confirm('Delete this brief and all its versions?')) return
  await deleteBrief(activeId.value)
  briefs.value = briefs.value.filter((b) => b.id !== activeId.value)
  activeId.value = null
  if (briefs.value.length) choose(briefs.value[0])
}

function diffCount(diff) {
  return DIFF_PARTS.reduce((sum, p) => sum + (diff[p.key]?.length || 0), 0)
}

onMounted(load)
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1>Living briefs</h1>
        <p>
          A saved answer to a research question. Change the sources and refresh: SourceTrack keeps
          every version and shows what changed.
        </p>
      </div>
    </div>

    <form class="card card-pad row" @submit.prevent="run('create')">
      <input
        v-model="question"
        class="input grow"
        placeholder="What is the strongest evidence on night shifts and patient safety?"
      />
      <button class="btn btn-primary" :disabled="working || !question.trim()">
        {{ working ? 'Writing…' : 'New brief' }}
      </button>
    </form>
    <p class="muted small">New briefs use the sources ticked on the left (none ticked = all).</p>

    <p v-if="error" class="alert alert-error">{{ error }}</p>
    <p v-if="loading" class="muted">Loading briefs…</p>

    <div v-else class="split">
      <aside class="stack">
        <div class="card card-pad"><SourcePicker v-model="selected" /></div>
        <div class="card">
          <p v-if="!briefs.length" class="muted inset">No briefs yet.</p>
          <button
            v-for="b in briefs"
            :key="b.id"
            :class="['brief-item', { active: b.id === activeId }]"
            @click="choose(b)"
          >
            <span class="q">{{ b.question }}</span>
            <span class="muted small num"
              >v{{ b.versions.length }} · {{ formatDate(b.created_at) }}</span
            >
          </button>
        </div>
      </aside>

      <div class="stack">
        <EmptyState
          v-if="!active"
          title="No brief selected"
          text="Write a research question above to create your first living brief."
        />

        <template v-else>
          <section class="card card-pad stack">
            <div class="row">
              <h2 class="grow">{{ active.question }}</h2>
              <button class="btn" :disabled="working" @click="run('refresh')">
                {{ working ? 'Refreshing…' : 'Refresh with ticked sources' }}
              </button>
              <button class="btn btn-ghost btn-danger" @click="remove">Delete</button>
            </div>
            <div class="row versions">
              <button
                v-for="(v, i) in active.versions"
                :key="v.version"
                :class="['btn', 'btn-sm', { 'btn-active': i === versionIndex }]"
                @click="versionIndex = i"
              >
                v{{ v.version }}
              </button>
              <span class="muted small num">
                {{ version.document_ids.length }} source(s) · {{ formatDate(version.created_at) }}
              </span>
            </div>
          </section>

          <section v-if="version.version > 1" class="card card-pad section">
            <p class="section-title">What changed since v{{ version.version - 1 }}</p>
            <p class="small muted">
              <span v-if="version.diff.added_documents.length">
                Added: {{ version.diff.added_documents.map(library.titleOf).join(', ') }}.
              </span>
              <span v-if="version.diff.removed_documents.length">
                Removed: {{ version.diff.removed_documents.map(library.titleOf).join(', ') }}.
              </span>
            </p>
            <p v-if="!diffCount(version.diff)" class="muted">No changes in the findings.</p>
            <template v-for="part in DIFF_PARTS" :key="part.key">
              <div v-if="version.diff[part.key]?.length" class="diff">
                <span :class="['badge', part.badge]">{{ part.title }}</span>
                <ul>
                  <li v-for="(line, i) in version.diff[part.key]" :key="i">{{ line }}</li>
                </ul>
              </div>
            </template>
          </section>

          <section class="card card-pad section">
            <p class="section-title">Findings</p>
            <FactList :facts="version.content.facts" empty="No findings could be verified." />
          </section>

          <section v-if="version.content.caveats.length" class="card card-pad section">
            <p class="section-title">Caveats · analyst opinion</p>
            <ul class="caveats">
              <li v-for="(c, i) in version.content.caveats" :key="i">{{ c }}</li>
            </ul>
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

.inset {
  padding: 12px;
}

.brief-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
  width: 100%;
  padding: 10px 12px;
  border: none;
  border-bottom: 1px solid var(--border);
  background: transparent;
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.brief-item:last-child {
  border-bottom: none;
}

.brief-item:hover {
  background: var(--subtle);
}

.brief-item.active {
  background: var(--accent-soft);
}

.q {
  font-weight: 500;
}

.btn-active {
  background: var(--accent-soft);
  border-color: var(--accent);
  color: var(--accent);
}

.versions {
  gap: 4px;
}

.diff ul,
.caveats {
  margin: 6px 0 0;
  padding-left: 20px;
}

.caveats li {
  color: var(--warn);
}
</style>
