import { apiRequest, sendJson, setToken } from './apiClient'

export async function login(email, password) {
  const data = await sendJson('/auth/login', 'POST', { email, password })
  setToken(data.access_token)
}

export async function register(email, password) {
  const data = await sendJson('/auth/register', 'POST', { email, password })
  setToken(data.access_token)
}

export function logout() {
  setToken(null)
}

export function getHealth() {
  return apiRequest('/health')
}
