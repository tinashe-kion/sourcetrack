<script setup>
import { computed, onMounted, ref } from 'vue'
import { useLibrary } from '@/stores/library'
import { deleteTask, extractTasks, listTasks, updateTask } from '@/services/taskService'
import { formatDate } from '@/utils/labels'
import SourcePicker from '@/components/SourcePicker.vue'
import CitationChip from '@/components/CitationChip.vue'
import EmptyState from '@/components/EmptyState.vue'

// Feature 2: Research Sprint Digest. Tasks are saved in PostgreSQL and link to their citation.
const KINDS = {
  question: { text: 'Research question', badge: 'badge-blue' },
  verify: { text: 'Verify', badge: 'badge-amber' },
  read: { text: 'Read / data', badge: 'badge' },
  write: { text: 'Writing', badge: 'badge-green' },
}

const library = useLibrary()
const selected = ref([])
const tasks = ref([])
const filter = ref('open')
const loading = ref(true)
const extracting = ref(false)
const error = ref('')
const message = ref('')

const visible = computed(() =>
  filter.value === 'all' ? tasks.value : tasks.value.filter((t) => t.status === filter.value),
)
const openCount = computed(() => tasks.value.filter((t) => t.status === 'open').length)

async function load() {
  loading.value = true
  error.value = ''
  try {
    tasks.value = await listTasks()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function extract() {
  extracting.value = true
  error.value = ''
  message.value = ''
  try {
    const found = await extractTasks(selected.value)
    message.value = `Added ${found.length} task(s) from your sources.`
    await load()
  } catch (err) {
    error.value = err.message
  } finally {
    extracting.value = false
  }
}

async function toggle(task) {
  const updated = await updateTask(task.id, { status: task.status === 'open' ? 'done' : 'open' })
  Object.assign(task, updated)
}

async function remove(task) {
  await deleteTask(task.id)
  tasks.value = tasks.value.filter((t) => t.id !== task.id)
}

onMounted(load)
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1>Sprint tasks</h1>
        <p>
          Follow-up questions, claims to verify, reading and writing steps pulled out of your
          sources. Each task links to the passage that triggered it.
        </p>
      </div>
    </div>

    <div class="split">
      <aside class="card card-pad stack">
        <SourcePicker v-model="selected" />
        <button class="btn btn-primary" :disabled="extracting" @click="extract">
          {{ extracting ? 'Reading sources…' : 'Generate sprint digest' }}
        </button>
      </aside>

      <div class="stack">
        <p v-if="message" class="alert">{{ message }}</p>
        <p v-if="error" class="alert alert-error">{{ error }}</p>

        <div class="card">
          <div class="toolbar row">
            <div class="filters">
              <button
                v-for="f in ['open', 'done', 'all']"
                :key="f"
                :class="['btn', 'btn-sm', { 'btn-active': filter === f }]"
                @click="filter = f"
              >
                {{ f }}
              </button>
            </div>
            <span class="spacer"></span>
            <span class="muted small num">{{ openCount }} open</span>
          </div>

          <p v-if="loading" class="muted inset">Loading tasks…</p>
          <div v-else-if="!visible.length" class="inset">
            <EmptyState
              :title="tasks.length ? `No ${filter} tasks` : 'No tasks yet'"
              :text="
                tasks.length
                  ? 'Switch the filter to see the rest.'
                  : 'Generate a sprint digest from your sources to get a list of next steps.'
              "
            />
          </div>
          <ul v-else class="list">
            <li
              v-for="task in visible"
              :key="task.id"
              :class="['task', { done: task.status === 'done' }]"
            >
              <input type="checkbox" :checked="task.status === 'done'" @change="toggle(task)" />
              <div class="body">
                <p class="title">
                  {{ task.title }}
                  <CitationChip v-if="task.citation" :citation="task.citation" />
                </p>
                <p class="muted small">
                  <span :class="['badge', KINDS[task.kind]?.badge]">{{
                    KINDS[task.kind]?.text
                  }}</span>
                  <span v-if="task.citation"> · {{ library.titleOf(task.citation.doc_id) }}</span>
                  · <span class="num">{{ formatDate(task.created_at) }}</span>
                </p>
              </div>
              <button class="btn btn-ghost btn-sm btn-danger" @click="remove(task)">Delete</button>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.toolbar {
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
}

.filters {
  display: flex;
  gap: 4px;
}

.filters .btn {
  text-transform: capitalize;
}

.btn-active {
  background: var(--accent-soft);
  border-color: var(--accent);
  color: var(--accent);
}

.inset {
  margin: 12px;
}

.list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.task {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px;
  border-bottom: 1px solid var(--border);
}

.task:last-child {
  border-bottom: none;
}

.task:hover {
  background: var(--subtle);
}

.task input {
  margin-top: 3px;
  accent-color: var(--accent);
}

.body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.title {
  font-weight: 500;
}

.done .title {
  color: var(--text-3);
  text-decoration: line-through;
}
</style>
