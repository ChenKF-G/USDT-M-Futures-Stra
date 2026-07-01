<template>
  <div class="layout">
    <!-- 左侧菜单 -->
    <div class="sidebar">
      <div class="menu-item" @click="$router.push('/')">
        策略管理
      </div>
      <div class="menu-item" @click="$router.push('/orders')">
        订单管理
      </div>
    </div>

<!-- 右侧内容 -->
<div class="content">
  <router-view />
</div>

  </div>
</template>

<style>
.layout {
  display: flex;
  height: 100vh;
}

.sidebar {
  width: 200px;
  border-right: 1px solid #ddd;
  padding: 10px;
}

.menu-item {
  padding: 10px;
  cursor: pointer;
}

.menu-item:hover {
  background: #f5f5f5;
}

.content {
  flex: 1;
  padding: 20px;
}
</style>
