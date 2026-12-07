<script setup>
defineProps({
  sessions: { type: Array, default: () => [] },
  activeId: { type: String, default: '' },
})
defineEmits(['select', 'create', 'delete'])
</script>

<template>
  <div class="session-list">
    <button class="new-btn" type="button" @click="$emit('create')">
      + 新建会话
    </button>
    <p class="hint">会话保存在后端 SQLite</p>

    <ul v-if="sessions.length" class="list">
      <li
        v-for="session in sessions"
        :key="session.id"
        :class="{ active: session.id === activeId }"
      >
        <button
          class="item"
          type="button"
          :title="session.id"
          @click="$emit('select', session.id)"
        >
          {{ session.id }}
        </button>
        <button
          class="del"
          type="button"
          title="删除会话"
          @click.stop="$emit('delete', session.id)"
        >
          ×
        </button>
      </li>
    </ul>
    <p v-else class="empty">还没有会话，点上面新建一个。</p>
  </div>
</template>

<style scoped>
.session-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  height: 100%;
}

.new-btn {
  padding: 10px 12px;
  border: none;
  border-radius: 10px;
  background: #2563eb;
  color: #fff;
  font-size: 14px;
  cursor: pointer;
  transition: background 0.2s;
}

.new-btn:hover {
  background: #1d4ed8;
}

.hint {
  margin: 0;
  color: #94a3b8;
  font-size: 12px;
}

.list {
  margin: 0;
  padding: 0;
  list-style: none;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

li {
  display: flex;
  align-items: center;
  border-radius: 8px;
}

li:hover,
li.active {
  background: #eef2ff;
}

.item {
  flex: 1;
  min-width: 0;
  padding: 8px 10px;
  border: none;
  background: none;
  text-align: left;
  color: #334155;
  font-size: 13px;
  cursor: pointer;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

li.active .item {
  color: #1d4ed8;
  font-weight: 600;
}

.del {
  border: none;
  background: none;
  color: #94a3b8;
  font-size: 16px;
  padding: 4px 8px;
  cursor: pointer;
}

.del:hover {
  color: #dc2626;
}

.empty {
  margin: 0;
  color: #94a3b8;
  font-size: 13px;
  line-height: 1.6;
}
</style>
