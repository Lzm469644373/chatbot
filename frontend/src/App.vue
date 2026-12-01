<script setup>
import { computed, reactive, ref } from 'vue'

const TOTAL = 40

const records = ref([])

const form = reactive({
  studentId: '',
  name: '',
  projectUrl: '',
  type: '个人主页',
  note: ''
})

const errors = reactive({
  studentId: '',
  name: '',
  projectUrl: ''
})

const submittedCount = computed(() => records.value.length)
const remainingCount = computed(() => Math.max(TOTAL - submittedCount.value, 0))
const rate = computed(() =>
  Math.min(100, Math.round((submittedCount.value / TOTAL) * 100))
)

const typeCounts = computed(() => {
  const counts = { personal: 0, chat: 0, other: 0 }
  records.value.forEach((record) => {
    if (record.type === '个人主页') counts.personal += 1
    else if (record.type === '聊天机器人') counts.chat += 1
    else counts.other += 1
  })
  return counts
})

const today = new Date().toLocaleDateString('zh-CN')
const noticeHtml =
  '请在 <strong>本周五 23:59</strong> 前提交你的项目地址，逾期视为未交。'
const guideUrl = 'https://cn.vuejs.org/guide/introduction.html'

let nextId = 1

function submitForm() {
  errors.studentId = form.studentId ? '' : '请输入学号'
  errors.name = form.name ? '' : '请输入姓名'
  errors.projectUrl = form.projectUrl ? '' : '请输入项目地址'

  if (errors.studentId || errors.name || errors.projectUrl) {
    return
  }

  records.value.push({
    id: nextId++,
    studentId: form.studentId,
    name: form.name,
    projectUrl: form.projectUrl,
    type: form.type,
    note: form.note
  })
  resetForm()
}

function resetForm() {
  form.studentId = ''
  form.name = ''
  form.projectUrl = ''
  form.type = '个人主页'
  form.note = ''
  errors.studentId = ''
  errors.name = ''
  errors.projectUrl = ''
}

function removeRecord(id) {
  records.value = records.value.filter((record) => record.id !== id)
}

function clearAll() {
  if (confirm('确定要清空所有提交记录吗？')) {
    records.value = []
  }
}
</script>

<template>
  <div class="board">
    <header class="card">
      <p class="eyebrow">Web 前端开发 · 个人主页</p>
      <h1>班级作业提交板</h1>
      <p class="date">今天：{{ today }}</p>

      <div class="notice">
        <p v-html="noticeHtml"></p>
        <a :href="guideUrl" target="_blank" rel="noopener">查看 Vue 官方文档</a>
      </div>
    </header>

    <section class="card">
      <div class="stats">
        <div class="stat">
          <span class="num">{{ submittedCount }}</span>
          <span class="label">已提交</span>
        </div>
        <div class="stat">
          <span class="num">{{ remainingCount }}</span>
          <span class="label">未提交</span>
        </div>
        <div class="stat">
          <span class="num">{{ rate }}%</span>
          <span class="label">完成率</span>
        </div>
      </div>

      <div class="type-stats">
        <span class="type-item">
          个人主页 <strong>{{ typeCounts.personal }}</strong>
        </span>
        <span class="type-item">
          聊天机器人 <strong>{{ typeCounts.chat }}</strong>
        </span>
        <span class="type-item">
          其他 <strong>{{ typeCounts.other }}</strong>
        </span>
      </div>

      <div class="progress">
        <div
          class="progress-bar"
          :class="{ done: rate >= 100, doing: rate > 0 && rate < 100 }"
          :style="{ width: rate + '%' }"
        ></div>
      </div>

      <p v-if="rate >= 100" class="status">全部提交完成，太棒了！</p>
      <p v-else-if="rate >= 50" class="status">已经过半，继续加油！</p>
      <p v-else class="status">刚刚开始，期待更多同学提交。</p>

      <p v-show="submittedCount > 0" class="hint">
        已有同学提交，记得检查项目链接是否可访问。
      </p>
    </section>

    <section class="card">
      <h2>提交作业</h2>

      <form class="form" @submit.prevent="submitForm">
        <div class="field">
          <label for="studentId">学号</label>
          <input
            id="studentId"
            v-model.trim="form.studentId"
            type="text"
            placeholder="例如 20230001"
          />
          <p v-if="errors.studentId" class="error">{{ errors.studentId }}</p>
        </div>

        <div class="field">
          <label for="name">姓名</label>
          <input
            id="name"
            v-model.trim="form.name"
            type="text"
            placeholder="你的姓名"
          />
          <p v-if="errors.name" class="error">{{ errors.name }}</p>
        </div>

        <div class="field full">
          <label for="projectUrl">项目地址</label>
          <input
            id="projectUrl"
            v-model.trim="form.projectUrl"
            type="text"
            placeholder="https://github.com/你的用户名/项目"
          />
          <p v-if="errors.projectUrl" class="error">{{ errors.projectUrl }}</p>
        </div>

        <div class="field">
          <label for="type">作业类型</label>
          <select id="type" v-model="form.type">
            <option>个人主页</option>
            <option>聊天机器人</option>
            <option>其他</option>
          </select>
        </div>

        <div class="field full">
          <div class="label-row">
            <label for="note">备注</label>
            <span class="counter">{{ form.note.length }}/100</span>
          </div>
          <textarea
            id="note"
            v-model="form.note"
            maxlength="100"
            placeholder="选填，最多 100 字"
          ></textarea>
        </div>

        <button class="submit" type="submit">提交记录</button>
      </form>
    </section>

    <section class="card">
      <div class="list-head">
        <h2>提交记录</h2>
        <button class="clear" type="button" @click="clearAll">清空</button>
      </div>

      <ul v-if="records.length" class="records">
        <li v-for="record in records" :key="record.id" class="record">
          <div class="record-head">
            <span class="badge">{{ record.type }}</span>
            <button
              class="remove"
              type="button"
              @click="removeRecord(record.id)"
            >
              删除
            </button>
          </div>

          <p class="who">
            <strong>{{ record.name }}</strong>
            <span>{{ record.studentId }}</span>
          </p>

          <a :href="record.projectUrl" target="_blank" rel="noopener">
            {{ record.projectUrl }}
          </a>

          <p v-if="record.note" class="note">备注：{{ record.note }}</p>
        </li>
      </ul>

      <p v-else class="empty">暂无提交记录</p>
    </section>
  </div>
</template>

<style scoped>
.board {
  max-width: 720px;
  margin: 0 auto;
  padding: 32px 16px 64px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.card {
  background: #ffffff;
  border: 1px solid #e8edf5;
  border-radius: 16px;
  padding: 24px;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
}

.eyebrow {
  margin: 0 0 6px;
  font-size: 13px;
  letter-spacing: 1px;
  color: #64748b;
}

h1 {
  margin: 0;
  font-size: 28px;
  color: #1e293b;
}

.date {
  margin: 8px 0 0;
  font-size: 14px;
  color: #64748b;
}

.notice {
  margin-top: 16px;
  padding: 12px 14px;
  border-left: 4px solid #3b82f6;
  border-radius: 8px;
  background: #f1f6ff;
}

.notice p {
  margin: 0 0 8px;
  line-height: 1.7;
  color: #334155;
}

.notice a {
  color: #2563eb;
  font-size: 14px;
  text-decoration: none;
}

.notice a:hover {
  text-decoration: underline;
}

.stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  text-align: center;
}

.stat {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 14px 8px;
  border-radius: 12px;
  background: #f8fafc;
}

.num {
  font-size: 26px;
  font-weight: 700;
  color: #1d4ed8;
}

.label {
  font-size: 13px;
  color: #64748b;
}

.progress {
  height: 12px;
  margin-top: 18px;
  border-radius: 999px;
  background: #e9eef7;
  overflow: hidden;
}

.progress-bar {
  height: 100%;
  width: 0;
  border-radius: inherit;
  background: #93b4f5;
  transition: width 0.35s ease;
}

.progress-bar.doing {
  background: linear-gradient(90deg, #60a5fa, #2563eb);
}

.progress-bar.done {
  background: linear-gradient(90deg, #34d399, #059669);
}

.status {
  margin: 10px 0 0;
  font-size: 14px;
  color: #475569;
}

.hint {
  display: inline-block;
  margin: 8px 0 0;
  padding: 4px 10px;
  border-radius: 999px;
  background: #ecfdf5;
  color: #0f766e;
  font-size: 13px;
}

.notice strong {
  color: #1d4ed8;
  font-weight: 700;
}

.type-stats {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}

.type-item {
  flex: 1;
  min-width: 110px;
  padding: 8px 10px;
  border-radius: 10px;
  background: #f8fafc;
  color: #64748b;
  font-size: 13px;
  text-align: center;
}

.type-item strong {
  margin-left: 4px;
  color: #1d4ed8;
}

.error {
  margin: 0;
  color: #dc2626;
  font-size: 13px;
}

.label-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
}

.counter {
  color: #94a3b8;
  font-size: 12px;
}

h2 {
  margin: 0 0 16px;
  font-size: 18px;
  color: #1e293b;
}

.form {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px 16px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.field.full {
  grid-column: 1 / -1;
}

label {
  font-size: 14px;
  color: #334155;
}

input,
select,
textarea {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #d7dfea;
  border-radius: 10px;
  background: #ffffff;
  color: #1f2937;
  font-size: 14px;
  font-family: inherit;
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s;
}

input:hover,
select:hover,
textarea:hover {
  border-color: #93b4e8;
}

input:focus,
select:focus,
textarea:focus {
  border-color: #2563eb;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}

textarea {
  min-height: 84px;
  resize: vertical;
}

.submit {
  grid-column: 1 / -1;
  padding: 12px;
  border: none;
  border-radius: 10px;
  background: #2563eb;
  color: #ffffff;
  font-size: 15px;
  cursor: pointer;
  transition: background 0.2s, transform 0.1s;
}

.submit:hover {
  background: #1d4ed8;
}

.submit:active {
  transform: translateY(1px);
}

.list-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.list-head h2 {
  margin: 0;
}

.clear {
  padding: 6px 12px;
  border: 1px solid #fecaca;
  border-radius: 8px;
  background: #ffffff;
  color: #b91c1c;
  font-size: 13px;
  cursor: pointer;
  transition: background 0.2s;
}

.clear:hover {
  background: #fef2f2;
}

.records {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.record {
  padding: 14px 16px;
  border: 1px solid #e8edf5;
  border-radius: 12px;
  background: #fcfdff;
}

.record-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.badge {
  padding: 3px 10px;
  border-radius: 999px;
  background: #eef2ff;
  color: #4338ca;
  font-size: 12px;
}

.remove {
  border: none;
  background: none;
  color: #94a3b8;
  font-size: 13px;
  cursor: pointer;
}

.remove:hover {
  color: #dc2626;
}

.who {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin: 0 0 6px;
}

.who span {
  color: #64748b;
  font-size: 13px;
}

.record a {
  color: #2563eb;
  font-size: 13px;
  text-decoration: none;
  word-break: break-all;
}

.record a:hover {
  text-decoration: underline;
}

.note {
  margin: 8px 0 0;
  color: #475569;
  font-size: 13px;
}

.empty {
  margin: 0;
  padding: 24px 0;
  text-align: center;
  color: #94a3b8;
}

@media (max-width: 600px) {
  .board {
    padding: 20px 12px 48px;
  }

  .card {
    padding: 18px;
  }

  .form {
    grid-template-columns: 1fr;
  }

  .stats {
    gap: 8px;
  }

  h1 {
    font-size: 22px;
  }
}
</style>
