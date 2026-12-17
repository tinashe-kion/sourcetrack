<script setup>
import { OPINION_KIND } from '@/utils/labels'

// Opinions are never from the sources, so they look different and carry a clear label.
defineProps({
  opinions: { type: Array, default: () => [] },
})
</script>

<template>
  <div v-for="(op, i) in opinions" :key="i" class="opinion">
    <p class="label">{{ OPINION_KIND[op.kind] || 'Opinion' }} · not from your sources</p>
    <p>{{ op.text }}</p>
  </div>
</template>

<style scoped>
.opinion {
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-left: 3px solid #f59e0b;
  border-radius: var(--radius);
  background: var(--warn-soft);
}

.label {
  margin-bottom: 2px;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--warn);
}
</style>
