<script setup>
import { computed } from 'vue'
import CitationChip from './CitationChip.vue'

// Shows text like "Errors rose [1]" with [1] turned into a clickable citation chip.
const props = defineProps({
  text: { type: String, required: true },
  citations: { type: Array, default: () => [] },
})

const parts = computed(() =>
  props.text.split(/(\[\d+\])/g).map((piece) => {
    const match = piece.match(/^\[(\d+)\]$/)
    const citation = match && props.citations.find((c) => c.marker === Number(match[1]))
    return citation ? { citation } : { text: piece }
  }),
)
</script>

<template>
  <p class="cited">
    <template v-for="(part, i) in parts" :key="i">
      <CitationChip v-if="part.citation" :citation="part.citation" />
      <template v-else>{{ part.text }}</template>
    </template>
  </p>
</template>

<style scoped>
.cited {
  line-height: 1.65;
  white-space: pre-wrap;
}
</style>
