// Thin fetch wrapper around the FastAPI backend.
const BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const body = await res.json()
      detail = body.detail || detail
    } catch {
      /* non-JSON error body */
    }
    throw new Error(detail)
  }
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  health: () => request('/api/health'),
  listHcps: () => request('/api/hcps'),
  listInteractions: (hcpId) =>
    request(`/api/interactions${hcpId ? `?hcp_id=${hcpId}` : ''}`),
  createInteraction: (payload) =>
    request('/api/interactions', { method: 'POST', body: JSON.stringify(payload) }),
  updateInteraction: (id, payload) =>
    request(`/api/interactions/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteInteraction: (id) =>
    request(`/api/interactions/${id}`, { method: 'DELETE' }),
  listFollowups: (hcpId) =>
    request(`/api/followups${hcpId ? `?hcp_id=${hcpId}` : ''}`),
  updateFollowup: (id, payload) =>
    request(`/api/followups/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  chat: (message, threadId) =>
    request('/api/chat', {
      method: 'POST',
      body: JSON.stringify({ message, thread_id: threadId }),
    }),
}
