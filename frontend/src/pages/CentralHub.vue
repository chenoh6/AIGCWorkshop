<template>
  <div class="hub">
    <div class="hub-hero">
      <div class="hub-hero-badge">国风 · 潮流水墨</div>
      <h1>提示词工作台</h1>
      <p class="hub-hero-sub">模板 · 人物卡 · 创意生成</p>
      <div class="hub-hero-brush"></div>
    </div>

    <el-tabs v-model="activeTab" class="hub-tabs">
      <el-tab-pane label="📄 模板" name="templates">
        <TemplatesTab />
      </el-tab-pane>
      <el-tab-pane label="🎴 人物卡" name="characters">
        <CharacterCardsTab />
      </el-tab-pane>
      <el-tab-pane label="✨ 创意图片生成器" name="generator">
        <GeneratorTab />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>
<script setup>
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TemplatesTab from '../components/hub/TemplatesTab.vue'
import CharacterCardsTab from '../components/hub/CharacterCardsTab.vue'
import GeneratorTab from '../components/hub/GeneratorTab.vue'

const route = useRoute()
const router = useRouter()
const activeTab = ref(route.query.tab || 'templates')

watch(activeTab, (tab) => {
  router.replace({ query: { ...route.query, tab } })
})
</script>
<style scoped>
.hub { padding: 24px; max-width: 1400px; margin: 0 auto; }
.hub-hero { text-align: center; padding: 40px 0 32px; position: relative; }
.hub-hero-badge {
  display: inline-block;
  font-family: 'ZCOOL XiaoWei', serif; font-size: 12px;
  color: #c9a84c; letter-spacing: 4px;
  padding: 4px 16px; border: 1px solid rgba(201,168,76,0.3);
  border-radius: 2px; margin-bottom: 16px;
}
.hub-hero h1 {
  font-size: 36px; color: #2c2416; font-weight: 700;
  letter-spacing: 6px; margin-bottom: 12px;
  font-family: 'ZCOOL XiaoWei', serif;
}
.hub-hero-sub { color: #6b5d4d; font-size: 15px; letter-spacing: 2px; }
.hub-hero-brush {
  width: 120px; height: 3px;
  background: linear-gradient(90deg, transparent, #c43a31, transparent);
  margin: 20px auto 0; border-radius: 2px;
}
.hub-tabs { margin-top: 8px; }
.hub-tabs :deep(.el-tabs__item) { font-size: 15px; color: #6b5d4d; }
.hub-tabs :deep(.el-tabs__item.is-active) { color: #c43a31; font-weight: 600; }
.hub-tabs :deep(.el-tabs__active-bar) { background: #c43a31; }
.hub-tabs :deep(.el-tabs__nav-wrap::after) { background: #e5dbcd; }
</style>
