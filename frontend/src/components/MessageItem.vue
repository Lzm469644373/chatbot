<script setup>
defineProps({
  message: { type: Object, required: true },
})
</script>

<template>
  <div class="msg" :class="message.role">
    <div class="meta">{{ message.role === 'user' ? '你' : '助手' }}</div>
    <div class="bubble">{{ message.content }}</div>
  </div>
</template>

<style scoped>
.msg {
  display: flex;
  flex-direction: column;
  max-width: 82%;
}

.msg.user {
  align-self: flex-end;
  align-items: flex-end;
}

.msg.assistant {
  align-self: flex-start;
  align-items: flex-start;
}

.meta {
  margin-bottom: 4px;
  padding: 0 4px;
  color: #94a3b8;
  font-size: 12px;
}

.bubble {
  padding: 10px 14px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
}

.msg.user .bubble {
  background: #2563eb;
  color: #fff;
  border-bottom-right-radius: 4px;
}

.msg.assistant .bubble {
  background: #f1f5f9;
  color: #1f2937;
  border-bottom-left-radius: 4px;
}
</style>
