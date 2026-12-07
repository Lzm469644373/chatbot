<script setup>
import { computed, nextTick, ref, watch } from 'vue'

import MessageItem from './MessageItem.vue'

const props = defineProps({
  messages: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  agentMode: { type: Boolean, default: false },
})

const box = ref(null)

const typing = computed(() => {
  const last = props.messages[props.messages.length - 1]
  return props.loading && last?.role === 'assistant' && !last.content
})

function scrollToBottom() {
  if (box.value) box.value.scrollTop = box.value.scrollHeight
}

watch(
  () => [props.messages.length, props.messages.at(-1)?.content],
  async () => {
    await nextTick()
    scrollToBottom()
  },
  { deep: true },
)
</script>

<template>
  <div ref="box" class="messages">
    <p v-if="!messages.length && !loading" class="empty">
      还没有消息，输入一句话开始聊天吧。
    </p>

    <div v-else class="list">
      <MessageItem
        v-for="message in messages"
        :key="message.key"
        :message="message"
      />
      <div v-if="typing" class="typing">
        <span></span><span></span><span></span>
        <em>{{ agentMode ? '正在思考，可能会联网搜索…' : '正在生成回复…' }}</em>
      </div>
    </div>
  </div>
</template>

<style scoped>
.messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px 22px;
  scroll-behavior: smooth;
}

.list {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-height: 100%;
}

.empty {
  margin: 60px auto 0;
  color: #94a3b8;
  font-size: 14px;
  text-align: center;
}

.typing {
  display: flex;
  gap: 5px;
  align-items: center;
  padding: 10px 14px;
  width: fit-content;
  border-radius: 12px;
  background: #f1f5f9;
}

.typing span {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #94a3b8;
  animation: bounce 1.2s infinite ease-in-out;
}

.typing span:nth-child(2) {
  animation-delay: 0.15s;
}

.typing span:nth-child(3) {
  animation-delay: 0.3s;
}

.typing em {
  margin-left: 8px;
  color: #64748b;
  font-size: 12px;
  font-style: normal;
}

@keyframes bounce {
  0%,
  80%,
  100% {
    transform: translateY(0);
    opacity: 0.5;
  }
  40% {
    transform: translateY(-4px);
    opacity: 1;
  }
}
</style>
