const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(
  /\/$/,
  '',
)

/**
 * Wrapper around fetch that resolves the FastAPI base URL and extracts error details.
 * @param {string} path
 * @param {RequestInit} [options]
 */
export async function apiRequest(path, options = {}) {
  const url = `${API_BASE_URL}${path}`

  let response
  try {
    response = await fetch(url, options)
  } catch {
    throw new Error(
      `Cannot reach backend server at ${API_BASE_URL}. Make sure FastAPI is running.`,
    )
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const errBody = await response.json()
      if (errBody?.detail) {
        message =
          typeof errBody.detail === 'string'
            ? errBody.detail
            : JSON.stringify(errBody.detail)
      }
    } catch {
      // Fallback to status text if response is not JSON
    }
    throw new Error(message)
  }

  if (response.status === 204) return null
  return response.json()
}