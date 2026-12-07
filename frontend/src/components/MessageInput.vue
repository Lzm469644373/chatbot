<script setup>
import { nextTick, ref } from 'vue'

const props = defineProps({
  loading: { type: Boolean, default: false },
})
const emit = defineEmits(['send', 'stop'])

const text = ref('')
const box = ref(null)

function resize() {
  if (!box.value) return
  box.value.style.height = 'auto'
  box.value.style.height = `${Math.min(box.value.scrollHeight, 160)}px`
}

function submit() {
  const value = text.value.trim()
  if (!value || props.loading) return
  emit('send', value)
  text.value = ''
  nextTick(resize)
}

function onKeydown(event) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    submit()
  }
}
</script>

<template>
  <form class="composer" @submit.prevent="submit">
    <textarea
      ref="box"
      v-model="text"
      rows="1"
      :placeholder="
        loading ? '正在生成，可点击停止…' : '输入消息，Enter 发送，Shift + Enter 换行'
      "
      @input="resize"
      @keydown="onKeydown"
    ></textarea>

    <button v-if="!loading" class="send" type="submit" :disabled="!text.trim()">
      发送
    </button>
    <button v-else class="stop" type="button" @click="$emit('stop')">停止</button>
  </form>
</template>

<style scoped>
.composer {
  display: flex;
  gap: 10px;
  align-items: flex-end;
  padding: 14px 18px;
  border-top: 1px solid #e5e9f2;
  background: #fff;
  border-radius: 0 0 16px 16px;
}

textarea {
  flex: 1;
  resize: none;
  min-height: 42px;
  max-height: 160px;
  padding: 11px 13px;
  border: 1px solid #dbe2ee;
  border-radius: 10px;
  font-size: 14px;
  line-height: 1.5;
  color: #1f2937;
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s;
}

textarea:hover {
  border-color: #b9c8e2;
}

textarea:focus {
  border-color: #2563eb;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}

button {
  padding: 11px 18px;
  border: none;
  border-radius: 10px;
  color: #fff;
  font-size: 14px;
  cursor: pointer;
  transition: background 0.2s;
}

.send {
  background: #2563eb;
}

.send:hover:not(:disabled) {
  background: #1d4ed8;
}

.send:disabled {
  background: #bfdbfe;
  cursor: not-allowed;
}

.stop {
  background: #ef4444;
}

.stop:hover {
  background: #dc2626;
}
</style>
