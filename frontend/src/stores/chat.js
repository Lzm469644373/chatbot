import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { api } from '@/api/client'
import { streamChat } from '@/api/stream'

export const useChatStore = defineStore('chat', () => {
  const sessions = ref([])
  const activeId = ref('')
  const messages = ref([])
  const loading = ref(false)
  const error = ref('')
  const steps = ref([])
  const sources = ref([])
  const agentMode = ref(false)

  let controller = null

  const activeSession = computed(
    () => sessions.value.find((item) => item.id === activeId.value) || null,
  )

  function newId() {
    const random =
      globalThis.crypto && crypto.randomUUID
        ? crypto.randomUUID().slice(0, 8)
        : Math.random().toString(36).slice(2, 10)
    return `s-${random}`
  }

  async function loadSessions() {
    const data = await api.listSessions()
    sessions.value = (data.sessions || []).map((id) => ({ id }))
    if (!activeId.value && sessions.value.length) {
      activeId.value = sessions.value[0].id
    }
    return sessions.value
  }

  async function loadMessages(id) {
    activeId.value = id
    loading.value = true
    error.value = ''
    steps.value = []
    sources.value = []
    try {
      const data = await api.listMessages(id)
      messages.value = (data.messages || []).map((message, index) => ({
        ...message,
        key: `${id}-${index}`,
      }))
    } catch (err) {
      messages.value = []
      if (err.status !== 404) error.value = err.message
    } finally {
      loading.value = false
    }
  }

  function createSession() {
    const id = newId()
    sessions.value.unshift({ id })
    activeId.value = id
    messages.value = []
    steps.value = []
    sources.value = []
    error.value = ''
    return id
  }

  async function removeSession(id) {
    await api.deleteSession(id)
    sessions.value = sessions.value.filter((item) => item.id !== id)
    if (activeId.value === id) {
      activeId.value = sessions.value[0]?.id || ''
      messages.value = []
      steps.value = []
      sources.value = []
    }
  }

  async function refreshSessions() {
    try {
      const data = await api.listSessions()
      sessions.value = (data.sessions || []).map((id) => ({ id }))
    } catch {
      // 刷新失败不影响当前对话
    }
  }

  async function send(text, { useAgent = false } = {}) {
    const content = (text || '').trim()
    if (!content || loading.value) return

    const id = activeId.value || createSession()
    if (!sessions.value.some((item) => item.id === id)) {
      sessions.value.unshift({ id })
    }
    activeId.value = id
    error.value = ''
    steps.value = []
    sources.value = []

    messages.value.push({ role: 'user', content, key: `user-${Date.now()}` })
    messages.value.push({
      role: 'assistant',
      content: '',
      key: `assistant-${Date.now()}`,
    })
    // 取数组里的响应式代理再修改，直接改原始对象不会触发视图更新
    const assistant = messages.value[messages.value.length - 1]

    loading.value = true
    controller = new AbortController()

    try {
      if (useAgent) {
        const data = await api.agent(id, content, controller.signal)
        assistant.content = data.reply
        steps.value = data.steps || []
        sources.value = data.sources || []
      } else {
        await streamChat({
          sessionId: id,
          message: content,
          signal: controller.signal,
          onDelta: (delta) => {
            assistant.content += delta
          },
        })
      }
      if (!assistant.content) assistant.content = '（模型没有返回内容）'
      await refreshSessions()
    } catch (err) {
      if (err.name === 'AbortError') {
        error.value = '已停止生成，已经生成的内容已保留'
      } else {
        messages.value = messages.value.filter((item) => item !== assistant)
        error.value = err.message || '请求失败'
      }
    } finally {
      loading.value = false
      controller = null
    }
  }

  function stop() {
    if (controller) controller.abort()
  }

  return {
    sessions,
    activeId,
    messages,
    loading,
    error,
    steps,
    sources,
    agentMode,
    activeSession,
    loadSessions,
    loadMessages,
    createSession,
    removeSession,
    send,
    stop,
  }
})
