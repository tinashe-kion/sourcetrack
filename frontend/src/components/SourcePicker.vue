<script setup>
import { useLibrary } from '@/stores/library'

// Pick which sources a feature should use. Nothing ticked means "all sources".
const selected = defineModel({ type: Array, default: () => [] })
const library = useLibrary()

function toggle(id) {
  selected.value = selected.value.includes(id)
    ? selected.value.filter((x) => x !== id)
    : [...selected.value, id]
}
</script>

<template>
  <div class="picker">
    <div class="row">
      <span class="section-title">Sources</span>
      <span class="spacer"></span>
      <span class="muted small num">
        {{ selected.length ? `${selected.length} selected` : 'All sources' }}
      </span>
    </div>
    <p v-if="library.loading" class="muted">Loading sources…</p>
    <p v-else-if="!library.documents.length" class="muted">
      No sources yet.
      <a href="#" @click.prevent="library.showAddSource = true">Add one</a> to get started.
    </p>
    <label v-for="doc in library.documents" v-else :key="doc.id" class="option">
      <input type="checkbox" :checked="selected.includes(doc.id)" @change="toggle(doc.id)" />
      <span class="title">{{ doc.title }}</span>
    </label>
  </div>
</template>

<style scoped>
.picker {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.option {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 6px;
  border-radius: var(--radius);
  cursor: pointer;
}

.option:hover {
  background: var(--subtle);
}

.option input {
  accent-color: var(--accent);
}

.title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
