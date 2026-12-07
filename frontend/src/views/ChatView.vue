<script setup>
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AgentSteps from '@/components/AgentSteps.vue'
import MessageInput from '@/components/MessageInput.vue'
import MessageList from '@/components/MessageList.vue'
import SessionList from '@/components/SessionList.vue'
import { useChatStore } from '@/stores/chat'

const store = useChatStore()
const route = useRoute()
const router = useRouter()
const toast = ref('')

watch(
  () => route.params.sessionId,
  async (raw) => {
    const id = Array.isArray(raw) ? raw[0] : raw
    if (!id) {
      try {
        if (!store.sessions.length) await store.loadSessions()
        const nextId = store.sessions[0]?.id || store.createSession()
        router.replace({ name: 'chat', params: { sessionId: nextId } })
      } catch (err) {
        toast.value = err.message || '无法加载会话列表，请确认后端已启动'
      }
      return
    }
    await store.loadMessages(id)
  },
  { immediate: true },
)

function onSelect(id) {
  if (id !== store.activeId) {
    router.push({ name: 'chat', params: { sessionId: id } })
  }
}

function onCreate() {
  const id = store.createSession()
  router.push({ name: 'chat', params: { sessionId: id } })
}

async function onDelete(id) {
  try {
    await store.removeSession(id)
    if (route.params.sessionId === id) {
      const next = store.sessions[0]?.id
      if (next) router.replace({ name: 'chat', params: { sessionId: next } })
      else router.replace({ name: 'chat' })
    }
  } catch (err) {
    toast.value = err.message
  }
}

function onSend(text) {
  store.send(text, { useAgent: store.agentMode })
}

function onStop() {
  store.stop()
}
</script>

<template>
  <div class="chat-page">
    <aside class="sidebar">
      <SessionList
        :sessions="store.sessions"
        :active-id="store.activeId"
        @select="onSelect"
        @create="onCreate"
        @delete="onDelete"
      />
    </aside>

    <section class="panel">
      <header class="panel-head">
        <div>
          <h2>{{ store.activeId || '未选择会话' }}</h2>
          <p>{{ store.agentMode ? 'Agent 模式：可联网搜索' : '普通对话模式' }}</p>
        </div>

        <label class="switch">
          <input v-model="store.agentMode" type="checkbox" />
          <span class="track"><span class="thumb"></span></span>
          <span class="label">Agent</span>
        </label>
      </header>

      <p v-if="toast" class="banner error">{{ toast }}</p>
      <p v-if="store.error" class="banner error">{{ store.error }}</p>

      <MessageList
        :messages="store.messages"
        :loading="store.loading"
        :agent-mode="store.agentMode"
      />
      <AgentSteps :steps="store.steps" :sources="store.sources" />
      <MessageInput :loading="store.loading" @send="onSend" @stop="onStop" />
    </section>
  </div>
</template>

<style scoped>
.chat-page {
  display: grid;
  grid-template-columns: 240px minmax(0, 1fr);
  gap: 16px;
  height: calc(100vh - 88px);
  max-width: 1180px;
  margin: 0 auto;
  padding: 0 20px 20px;
}

.sidebar {
  background: #fff;
  border: 1px solid #e5e9f2;
  border-radius: 16px;
  padding: 16px 14px;
  overflow: hidden;
}

.panel {
  display: flex;
  flex-direction: column;
  min-width: 0;
  background: #fff;
  border: 1px solid #e5e9f2;
  border-radius: 16px;
  overflow: hidden;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.05);
}

.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 16px 20px;
  border-bottom: 1px solid #eef2f7;
}

.panel-head h2 {
  margin: 0;
  font-size: 17px;
  color: #1e293b;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.panel-head p {
  margin: 4px 0 0;
  color: #94a3b8;
  font-size: 12px;
}

.switch {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  user-select: none;
}

.switch input {
  display: none;
}

.track {
  width: 40px;
  height: 22px;
  border-radius: 999px;
  background: #cbd5e1;
  padding: 2px;
  transition: background 0.2s;
}

.thumb {
  display: block;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #fff;
  transition: transform 0.2s;
}

.switch input:checked + .track {
  background: #2563eb;
}

.switch input:checked + .track .thumb {
  transform: translateX(18px);
}

.label {
  color: #475569;
  font-size: 13px;
}

.banner {
  margin: 10px 18px 0;
  padding: 9px 12px;
  border-radius: 10px;
  font-size: 13px;
}

.banner.error {
  background: #fef2f2;
  color: #b91c1c;
}

@media (max-width: 860px) {
  .chat-page {
    grid-template-columns: 1fr;
    height: auto;
    min-height: calc(100vh - 88px);
    padding: 0 12px 16px;
  }

  .sidebar {
    max-height: 190px;
    overflow-y: auto;
  }

  .panel {
    min-height: 60vh;
  }
}
</style>
