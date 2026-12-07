<script setup>
defineProps({
  steps: { type: Array, default: () => [] },
  sources: { type: Array, default: () => [] },
})
</script>

<template>
  <section v-if="steps.length || sources.length" class="agent-steps">
    <div class="head">
      <span class="badge">Agent</span>
      <span class="title">工具调用过程</span>
    </div>

    <ul v-if="steps.length" class="steps">
      <li v-for="(step, index) in steps" :key="index">
        <span class="dot"></span>
        搜索「{{ step.query }}」
        <span v-if="step.error" class="error">失败：{{ step.error }}</span>
        <span v-else class="count">{{ step.count }} 条结果</span>
      </li>
    </ul>

    <div v-if="sources.length" class="sources">
      <span class="sources-title">来源</span>
      <a
        v-for="source in sources"
        :key="source.url"
        :href="source.url"
        target="_blank"
        rel="noopener"
      >
        {{ source.title || source.url }}
      </a>
    </div>
  </section>
</template>

<style scoped>
.agent-steps {
  margin: 0 18px 12px;
  padding: 12px 14px;
  border: 1px solid #dbeafe;
  border-radius: 12px;
  background: #f8fbff;
}

.head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.badge {
  padding: 2px 8px;
  border-radius: 999px;
  background: #dbeafe;
  color: #1d4ed8;
  font-size: 12px;
}

.title {
  color: #475569;
  font-size: 13px;
}

.steps {
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.steps li {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  color: #334155;
  font-size: 13px;
}

.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #3b82f6;
}

.count {
  color: #64748b;
}

.error {
  color: #b91c1c;
}

.sources {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 12px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed #dbeafe;
}

.sources-title {
  color: #64748b;
  font-size: 12px;
}

.sources a {
  color: #2563eb;
  font-size: 12px;
  text-decoration: none;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sources a:hover {
  text-decoration: underline;
}
</style>
