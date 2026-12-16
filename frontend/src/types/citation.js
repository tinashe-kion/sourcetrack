/**
 * Contract shape matching docs/citation-format.md
 * @typedef {Object} Citation
 * @property {string} id            - e.g., "cit_1"
 * @property {number} index         - Inline marker number [1], [2], etc.
 * @property {string} source_id     - Matches SourceDocument.id
 * @property {string} source_title  - Display name of the document
 * @property {string} location      - e.g., "Page 4, Section 2.1" or "Chunk #3"
 * @property {string} snippet       - Exact quoted passage from the source
 * @property {string} full_context  - Surrounding paragraph so highlights stand out
 */

/**
 * @typedef {Object} QueryResponse
 * @property {string} answer
 * @property {Citation[]} citations
 */
export {}
