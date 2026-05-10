<template>
  <el-header class="nav-header">
    <div class="nav-inner">
      <router-link to="/" class="logo">
        <span class="logo-ink">墨</span>
        <span class="logo-text">AIGC 提示词工作台</span>
      </router-link>
      <el-menu mode="horizontal" :default-active="active" router>
        <el-menu-item index="/"><span class="menu-icon">🏠</span> 首页</el-menu-item>
        <el-menu-item index="/modules"><span class="menu-icon">📦</span> 素材管理</el-menu-item>
        <el-menu-item index="/assets"><span class="menu-icon">🏛️</span> 资产库</el-menu-item>
      </el-menu>
      <div class="nav-seal">水墨 · 潮</div>
    </div>
  </el-header>
</template>
<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
const route = useRoute()
const active = computed(() => route.path)
</script>
<style scoped>
.nav-header {
  background: linear-gradient(135deg, #2c2416 0%, #3a3020 100%);
  border-bottom: 2px solid #c9a84c;
  padding: 0;
  height: 60px;
  display: flex;
  align-items: center;
}
.nav-inner {
  display: flex;
  align-items: center;
  width: 100%;
  max-width: 1400px;
  margin: 0 auto;
  padding: 0 24px;
}
.logo {
  display: flex;
  align-items: center;
  gap: 10px;
  text-decoration: none;
  margin-right: 40px;
}
.logo-ink {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  background: #c43a31;
  color: #f7f2e9;
  font-size: 20px;
  font-weight: 700;
  border-radius: 4px;
  font-family: 'ZCOOL XiaoWei', serif;
  transform: rotate(-3deg);
}
.logo-text {
  font-size: 16px;
  font-weight: 600;
  color: #f0e8d9;
  letter-spacing: 1px;
  font-family: 'Noto Serif SC', serif;
}
.el-menu { background: transparent; border-bottom: none; flex: 1; }
.el-menu-item { color: #b09f84 !important; font-size: 14px !important; }
.el-menu-item:hover { background: rgba(240,232,217,0.08) !important; color: #f0e8d9 !important; }
.el-menu-item.is-active { color: #c9a84c !important; }
.menu-icon { margin-right: 4px; }
.nav-seal {
  font-family: 'ZCOOL XiaoWei', serif;
  font-size: 12px;
  color: #c9a84c;
  letter-spacing: 3px;
  padding: 4px 12px;
  border: 1px solid rgba(201,168,76,0.3);
  border-radius: 3px;
  transform: rotate(1deg);
}
</style>
