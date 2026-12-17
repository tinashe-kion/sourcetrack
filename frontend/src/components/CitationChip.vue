<script setup>
import { useLibrary } from '@/stores/library'

const props = defineProps({
  citation: { type: Object, required: true },
  grounding: { type: String, default: null },
})

const library = useLibrary()
</script>

<template>
  <button
    class="chip num"
    :title="`${library.titleOf(props.citation.doc_id)}: “${props.citation.quote}”`"
    @click="library.inspect(props.citation, props.grounding)"
  >
    {{ props.citation.marker }}
  </button>
</template>

<style scoped>
.chip {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  height: 18px;
  margin: 0 1px;
  padding: 0 4px;
  border: 1px solid var(--border-strong);
  border-radius: 4px;
  background: var(--surface);
  color: var(--accent);
  font-size: 11px;
  font-weight: 600;
  vertical-align: 1px;
  cursor: pointer;
}

.chip:hover {
  border-color: var(--accent);
  background: var(--accent-soft);
}
</style>
