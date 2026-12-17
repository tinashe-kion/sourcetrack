const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(
  /\/$/,
  '',
)

const TOKEN_KEY = 'sourcetrack_token'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

/**
 * Wrapper around fetch: adds the base URL and the login token, and turns errors into messages.
 * @param {string} path
 * @param {RequestInit} [options]
 */
export async function apiRequest(path, options = {}) {
  const headers = { ...options.headers }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`

  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers })
  } catch {
    throw new Error(`Cannot reach the SourceTrack server at ${API_BASE_URL}. Is it running?`)
  }

  if (response.status === 401 && token) {
    setToken(null)
    window.location.href = '/login'
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const body = await response.json()
      if (typeof body?.detail === 'string') message = body.detail
      else if (Array.isArray(body?.detail)) message = body.detail.map((d) => d.msg).join(', ')
    } catch {
      // The error body was not JSON, keep the status message
    }
    throw new Error(message)
  }

  if (response.status === 204) return null
  return response.json()
}

/** Shortcut for JSON POST/PATCH/PUT requests. */
export function sendJson(path, method, body) {
  return apiRequest(path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}
