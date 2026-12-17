<script setup>
import CitationChip from './CitationChip.vue'
import { GROUNDING } from '@/utils/labels'

// Source-grounded facts. Every fact here has at least one checked citation.
defineProps({
  facts: { type: Array, default: () => [] },
  empty: { type: String, default: 'No facts from your sources.' },
})
</script>

<template>
  <p v-if="!facts.length" class="muted">{{ empty }}</p>
  <ul v-else class="facts">
    <li v-for="(fact, i) in facts" :key="i" class="fact">
      <p>
        {{ fact.statement }}
        <CitationChip
          v-for="c in fact.citations"
          :key="c.marker"
          :citation="c"
          :grounding="fact.grounding"
        />
      </p>
      <span v-if="fact.grounding" :class="['badge', GROUNDING[fact.grounding]?.badge]">
        {{ GROUNDING[fact.grounding]?.text }}
      </span>
    </li>
  </ul>
</template>

<style scoped>
.facts {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
}

.fact {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px solid var(--border);
}

.fact:last-child {
  border-bottom: none;
}
</style>
