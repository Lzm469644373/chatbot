<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { useChatStore } from '@/stores/chat'

const store = useChatStore()
const router = useRouter()
const toast = ref('')

onMounted(async () => {
  try {
    await store.loadSessions()
  } catch (err) {
    toast.value = err.message
  }
})

function open(id) {
  router.push({ name: 'chat', params: { sessionId: id } })
}

async function remove(id) {
  try {
    await store.removeSession(id)
  } catch (err) {
    toast.value = err.message
  }
}
</script>

<template>
  <section class="sessions-page">
    <header class="head">
      <h1>会话管理</h1>
      <p>会话与消息都存在后端 SQLite 里，刷新页面或重启服务都不会丢。</p>
    </header>

    <p v-if="toast" class="error">{{ toast }}</p>

    <div v-if="store.sessions.length" class="grid">
      <article v-for="session in store.sessions" :key="session.id" class="card">
        <code>{{ session.id }}</code>
        <div class="actions">
          <button class="open" type="button" @click="open(session.id)">打开</button>
          <button class="danger" type="button" @click="remove(session.id)">
            删除
          </button>
        </div>
      </article>
    </div>
    <p v-else class="empty">还没有会话，去聊天页新建一个吧。</p>

    <RouterLink class="back" to="/chat">← 回到聊天</RouterLink>
  </section>
</template>

<style scoped>
.sessions-page {
  max-width: 900px;
  margin: 0 auto;
  padding: 8px 20px 40px;
}

.head h1 {
  margin: 0 0 6px;
  font-size: 24px;
  color: #1e293b;
}

.head p {
  margin: 0 0 18px;
  color: #64748b;
  font-size: 14px;
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 12px;
}

.card {
  padding: 16px;
  border: 1px solid #e5e9f2;
  border-radius: 14px;
  background: #fff;
  box-shadow: 0 6px 18px rgba(15, 23, 42, 0.04);
}

code {
  display: block;
  color: #1e293b;
  font-size: 14px;
  word-break: break-all;
}

.actions {
  display: flex;
  gap: 8px;
  margin-top: 14px;
}

button {
  padding: 7px 14px;
  border: none;
  border-radius: 8px;
  font-size: 13px;
  cursor: pointer;
}

.open {
  background: #2563eb;
  color: #fff;
}

.open:hover {
  background: #1d4ed8;
}

.danger {
  background: #fef2f2;
  color: #b91c1c;
}

.danger:hover {
  background: #fee2e2;
}

.error {
  color: #b91c1c;
  font-size: 13px;
}

.empty {
  color: #94a3b8;
  font-size: 14px;
}

.back {
  display: inline-block;
  margin-top: 20px;
  color: #2563eb;
  font-size: 14px;
  text-decoration: none;
}

.back:hover {
  text-decoration: underline;
}
</style>
