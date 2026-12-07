<script setup>
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <div class="shell">
    <header class="topbar">
      <RouterLink class="brand" to="/chat">
        <span class="dot"></span>
        Agent 聊天助手
      </RouterLink>

      <nav class="nav">
        <RouterLink to="/chat">聊天</RouterLink>
        <RouterLink to="/about">会话</RouterLink>
      </nav>
    </header>

    <main class="page">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
.shell {
  min-height: 100vh;
}

.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  max-width: 1180px;
  margin: 0 auto;
  padding: 18px 20px 14px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #0f172a;
  font-size: 16px;
  font-weight: 700;
  text-decoration: none;
}

.dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #2563eb;
  box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.15);
}

.nav {
  display: flex;
  gap: 6px;
  padding: 4px;
  border-radius: 999px;
  background: #e9eef7;
}

.nav a {
  padding: 7px 16px;
  border-radius: 999px;
  color: #475569;
  font-size: 14px;
  text-decoration: none;
  transition: background 0.2s, color 0.2s;
}

.nav a:hover {
  color: #1d4ed8;
}

.nav a.router-link-active {
  background: #fff;
  color: #1d4ed8;
  box-shadow: 0 1px 4px rgba(15, 23, 42, 0.08);
}

.page {
  padding-bottom: 24px;
}
</style>
