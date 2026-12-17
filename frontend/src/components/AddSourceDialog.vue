<script setup>
import { ref } from 'vue'
import { useLibrary } from '@/stores/library'
import { addTextDocument, uploadDocument } from '@/services/documentService'

const library = useLibrary()
const mode = ref('file')
const file = ref(null)
const title = ref('')
const content = ref('')
const tags = ref('')
const saving = ref(false)
const error = ref('')

function pickFile(event) {
  file.value = event.target.files[0] || null
}

async function save() {
  error.value = ''
  saving.value = true
  try {
    if (mode.value === 'file') {
      if (!file.value) throw new Error('Choose a PDF, DOCX, TXT or MD file first.')
      await uploadDocument(file.value, tags.value)
    } else {
      if (!content.value.trim()) throw new Error('Paste some text first.')
      const tagList = tags.value.split(',').map((t) => t.trim())
      await addTextDocument(title.value.trim() || 'Pasted note', content.value, tagList)
    }
    await library.loadDocuments()
    library.showAddSource = false
  } catch (err) {
    error.value = err.message
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="backdrop" @click.self="library.showAddSource = false">
    <form class="dialog card" @submit.prevent="save">
      <div class="row">
        <h2>Add a source</h2>
        <span class="spacer"></span>
        <button type="button" class="btn btn-ghost btn-sm" @click="library.showAddSource = false">
          Cancel
        </button>
      </div>

      <div class="tabs">
        <button type="button" :class="{ active: mode === 'file' }" @click="mode = 'file'">
          Upload file
        </button>
        <button type="button" :class="{ active: mode === 'text' }" @click="mode = 'text'">
          Paste text
        </button>
      </div>

      <div v-if="mode === 'file'" class="field">
        <label for="file">File (PDF, DOCX, TXT or MD, up to 10 MB)</label>
        <input
          id="file"
          type="file"
          accept=".pdf,.docx,.txt,.md"
          class="input"
          @change="pickFile"
        />
      </div>

      <template v-else>
        <div class="field">
          <label for="title">Title</label>
          <input
            id="title"
            v-model="title"
            class="input"
            placeholder="Ward 4B incident log, March 2025"
          />
        </div>
        <div class="field">
          <label for="content">Text</label>
          <textarea
            id="content"
            v-model="content"
            class="textarea"
            rows="8"
            placeholder="Paste meeting notes, an article or interview transcript…"
          ></textarea>
        </div>
      </template>

      <div class="field">
        <label for="tags">Tags (comma separated, optional)</label>
        <input id="tags" v-model="tags" class="input" placeholder="nursing, shift-work" />
      </div>

      <p v-if="error" class="alert alert-error">{{ error }}</p>

      <div class="row">
        <span class="spacer"></span>
        <button class="btn btn-primary" :disabled="saving">
          {{ saving ? 'Processing…' : 'Add source' }}
        </button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.backdrop {
  position: fixed;
  inset: 0;
  z-index: 40;
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding: 10vh 16px 16px;
  background: rgba(24, 24, 27, 0.25);
}

.dialog {
  width: min(520px, 100%);
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.tabs {
  display: flex;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 2px;
  background: var(--subtle);
}

.tabs button {
  flex: 1;
  height: 28px;
  border: none;
  border-radius: 4px;
  background: transparent;
  font: inherit;
  font-weight: 500;
  color: var(--text-2);
  cursor: pointer;
}

.tabs button.active {
  background: var(--surface);
  color: var(--text);
  box-shadow: 0 0 0 1px var(--border);
}
</style>
