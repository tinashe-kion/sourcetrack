<script setup>
import { ref } from 'vue'
import { uploadSourceFile, addSourceTextOrUrl } from '@/services/sourceService'

const emit = defineEmits(['source-added'])

const isDragging = ref(false)
const isUploading = ref(false)
const errorMessage = ref('')
const activeTab = ref('file') // 'file' | 'text'

// Raw text / URL form state
const noteTitle = ref('')
const noteContent = ref('')
const sourceType = ref('txt')

const ALLOWED_EXTENSIONS = ['.pdf', '.txt', '.md']
const MAX_SIZE_MB = 10

function validateFile(file) {
  const name = file.name.toLowerCase()
  const validExt = ALLOWED_EXTENSIONS.some((ext) => name.endsWith(ext))
  if (!validExt) {
    return `Unsupported file type. Please upload ${ALLOWED_EXTENSIONS.join(', ')}.`
  }
  if (file.size > MAX_SIZE_MB * 1024 * 1024) {
    return `File exceeds ${MAX_SIZE_MB}MB limit.`
  }
  return null
}

async function processFiles(fileList) {
  errorMessage.value = ''
  const files = Array.from(fileList)
  if (!files.length) return

  isUploading.value = true
  try {
    for (const file of files) {
      const validationError = validateFile(file)
      if (validationError) {
        errorMessage.value = validationError
        continue
      }
      const created = await uploadSourceFile(file)
      emit('source-added', created)
    }
  } catch (err) {
    errorMessage.value = err.message || 'Upload failed.'
  } finally {
    isUploading.value = false
  }
}

function onDrop(event) {
  isDragging.value = false
  processFiles(event.dataTransfer?.files || [])
}

function onFileSelect(event) {
  processFiles(event.target?.files || [])
  event.target.value = ''
}

async function handleManualSubmit() {
  errorMessage.value = ''
  if (!noteContent.value.trim()) {
    errorMessage.value = 'Please enter some text or a URL before adding.'
    return
  }

  isUploading.value = true
  try {
    const created = await addSourceTextOrUrl({
      title: noteTitle.value || (sourceType.value === 'url' ? noteContent.value : 'Pasted Note'),
      content: noteContent.value,
      source_type: sourceType.value,
    })
    emit('source-added', created)
    noteTitle.value = ''
    noteContent.value = ''
  } catch (err) {
    errorMessage.value = err.message || 'Could not add source.'
  } finally {
    isUploading.value = false
  }
}
</script>

<template>
  <section class="uploader-card">
    <div class="tabs">
      <button
        type="button"
        :class="['tab-btn', { active: activeTab === 'file' }]"
        @click="activeTab = 'file'"
      >
        Upload Document
      </button>
      <button
        type="button"
        :class="['tab-btn', { active: activeTab === 'text' }]"
        @click="activeTab = 'text'"
      >
        Paste Text / URL
      </button>
    </div>

    <!-- Drag & Drop Zone -->
    <div
      v-if="activeTab === 'file'"
      :class="['drop-zone', { dragging: isDragging }]"
      @dragover.prevent="isDragging = true"
      @dragleave.prevent="isDragging = false"
      @drop.prevent="onDrop"
    >
      <p class="drop-title">
        {{ isUploading ? 'Processing document...' : 'Drag & drop files here' }}
      </p>
      <p class="drop-hint">Supports PDF, Markdown (.md), and Text (.txt) up to 10MB</p>

      <label class="browse-btn">
        Browse Files
        <input
          type="file"
          accept=".pdf,.txt,.md"
          multiple
          :disabled="isUploading"
          @change="onFileSelect"
        />
      </label>
    </div>

    <!-- Paste Text / URL Form -->
    <form v-else class="manual-form" @submit.prevent="handleManualSubmit">
      <div class="form-row">
        <input
          v-model="noteTitle"
          type="text"
          placeholder="Source title (e.g., Week 3 Lecture Notes)"
          class="text-input"
        />
        <select v-model="sourceType" class="select-input">
          <option value="txt">Raw Text</option>
          <option value="url">Web URL</option>
        </select>
      </div>

      <textarea
        v-model="noteContent"
        rows="4"
        :placeholder="
          sourceType === 'url'
            ? 'https://example.com/article'
            : 'Paste source text or study notes here...'
        "
        class="textarea-input"
      ></textarea>

      <button type="submit" class="submit-btn" :disabled="isUploading">
        {{ isUploading ? 'Adding...' : 'Add Source' }}
      </button>
    </form>

    <p v-if="errorMessage" class="error-banner">{{ errorMessage }}</p>
  </section>
</template>

<style scoped>
.uploader-card {
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  padding: 1.25rem;
  background: #ffffff;
}
.tabs {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1rem;
}
.tab-btn {
  padding: 0.45rem 0.9rem;
  border: 1px solid #d1d5db;
  background: #f9fafb;
  border-radius: 6px;
  cursor: pointer;
  font-weight: 500;
}
.tab-btn.active {
  background: #2563eb;
  color: #ffffff;
  border-color: #2563eb;
}
.drop-zone {
  border: 2px dashed #cbd5e1;
  border-radius: 8px;
  padding: 2rem 1rem;
  text-align: center;
  background: #f8fafc;
  transition: all 0.15s ease;
}
.drop-zone.dragging {
  border-color: #2563eb;
  background: #eff6ff;
}
.drop-title {
  font-weight: 600;
  margin: 0 0 0.25rem;
}
.drop-hint {
  font-size: 0.875rem;
  color: #64748b;
  margin: 0 0 1rem;
}
.browse-btn {
  display: inline-block;
  padding: 0.5rem 1rem;
  background: #2563eb;
  color: #ffffff;
  border-radius: 6px;
  cursor: pointer;
  font-size: 0.9rem;
  font-weight: 500;
}
.browse-btn input {
  display: none;
}
.manual-form {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}
.form-row {
  display: flex;
  gap: 0.5rem;
}
.text-input,
.select-input,
.textarea-input {
  padding: 0.55rem 0.75rem;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  font-family: inherit;
}
.text-input {
  flex: 1;
}
.submit-btn {
  align-self: flex-start;
  padding: 0.55rem 1.1rem;
  background: #2563eb;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  font-weight: 500;
  cursor: pointer;
}
.submit-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.error-banner {
  margin-top: 0.75rem;
  color: #dc2626;
  font-size: 0.875rem;
}
</style>
