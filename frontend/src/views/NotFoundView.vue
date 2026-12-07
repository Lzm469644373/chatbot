<template>
  <section class="not-found">
    <p class="code">404</p>
    <h1>页面不存在</h1>
    <p class="desc">你访问的地址不在这个应用里。</p>
    <RouterLink class="back" to="/chat">回到聊天页</RouterLink>
  </section>
</template>

<style scoped>
.not-found {
  max-width: 520px;
  margin: 60px auto;
  padding: 40px 24px;
  text-align: center;
  background: #fff;
  border: 1px solid #e5e9f2;
  border-radius: 18px;
}

.code {
  margin: 0;
  color: #bfdbfe;
  font-size: 72px;
  font-weight: 800;
  line-height: 1;
}

h1 {
  margin: 12px 0 6px;
  color: #1e293b;
  font-size: 22px;
}

.desc {
  margin: 0 0 20px;
  color: #64748b;
  font-size: 14px;
}

.back {
  display: inline-block;
  padding: 10px 18px;
  border-radius: 10px;
  background: #2563eb;
  color: #fff;
  text-decoration: none;
  font-size: 14px;
}

.back:hover {
  background: #1d4ed8;
}
</style>
