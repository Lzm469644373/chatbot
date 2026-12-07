// 开发环境走 Vite 代理 /api → 127.0.0.1:8000；
// 生产环境由 FastAPI 同源托管，BASE 为空字符串，请求直接打到 /chat 等接口。
export const API_BASE =
  import.meta.env.VITE_API_BASE || (import.meta.env.DEV ? '/api' : '')

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    const networkError = new Error('网络连接失败，请确认后端已启动')
    networkError.status = 0
    throw networkError
  }

  if (!response.ok) {
    let detail = ''
    try {
      const data = await response.json()
      detail =
        typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
    } catch {
      detail = await response.text().catch(() => '')
    }
    const error = new Error(detail || `HTTP ${response.status}`)
    error.status = response.status
    throw error
  }

  if (response.status === 204) return null
  return response.json()
}

export const api = {
  listSessions: () => request('/sessions'),
  listMessages: (id, keyword = '') =>
    request(
      `/sessions/${encodeURIComponent(id)}/messages${
        keyword ? `?keyword=${encodeURIComponent(keyword)}` : ''
      }`,
    ),
  deleteSession: (id) =>
    request(`/sessions/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  chat: (sessionId, message) =>
    request('/chat', {
      method: 'POST',
      body: JSON.stringify({ session_id: sessionId, message }),
    }),
  agent: (sessionId, message, signal) =>
    request('/agent', {
      method: 'POST',
      body: JSON.stringify({ session_id: sessionId, message }),
      signal,
    }),
}
