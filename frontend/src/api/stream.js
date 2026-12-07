import { API_BASE } from './client'

/** 普通聊天：读取 /chat/stream 的分块文本并逐段回调。 */
export async function streamChat({ sessionId, message, signal, onDelta }) {
  let response
  try {
    response = await fetch(`${API_BASE}/chat/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: sessionId, message }),
      signal,
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error('网络连接失败，请确认后端已启动')
  }

  if (!response.ok) {
    let detail = ''
    try {
      const data = await response.json()
      detail = typeof data.detail === 'string' ? data.detail : ''
    } catch {
      detail = await response.text().catch(() => '')
    }
    const error = new Error(detail || `HTTP ${response.status}`)
    error.status = response.status
    throw error
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    onDelta(decoder.decode(value, { stream: true }))
  }
}
