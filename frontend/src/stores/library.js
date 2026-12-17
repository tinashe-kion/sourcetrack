import { defineStore } from 'pinia'
import { getToken } from '@/services/apiClient'
import { getDocument, listDocuments } from '@/services/documentService'

/** Shared app state: who is logged in, the list of sources and the open citation. */
export const useLibrary = defineStore('library', {
  state: () => ({
    loggedIn: Boolean(getToken()),
    documents: [],
    loading: false,
    error: '',
    fullTexts: {},
    inspected: null,
    showAddSource: false,
  }),

  getters: {
    titleOf: (state) => (id) => state.documents.find((d) => d.id === id)?.title || `Source #${id}`,
  },

  actions: {
    async loadDocuments() {
      this.loading = true
      this.error = ''
      try {
        this.documents = await listDocuments()
      } catch (err) {
        this.error = err.message
      } finally {
        this.loading = false
      }
    },

    async fullText(id) {
      if (!this.fullTexts[id]) {
        const doc = await getDocument(id)
        this.fullTexts[id] = doc.full_text
      }
      return this.fullTexts[id]
    },

    /** Open the Quote-in-Context inspector for one citation. */
    inspect(citation, grounding = null) {
      this.inspected = { citation, grounding }
    },

    closeInspector() {
      this.inspected = null
    },
  },
})
