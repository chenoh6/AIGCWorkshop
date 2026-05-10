<template>
  <div class="home-page">
    <div class="hero">
      <div class="hero-badge">国风 · 潮流水墨</div>
      <h1>提示词工作台</h1>
      <p class="hero-sub">10 面板模块化拼装 · 标签组合生成 · 一键复制</p>
      <div class="hero-brush"></div>
    </div>
    <div class="toolbar">
      <el-input v-model="search" placeholder="搜索模板..." clearable style="width:320px" @input="load" />
      <el-button type="primary" @click="$router.push('/workbench')">🛠️ 打开工作台</el-button>
    </div>
    <div v-if="!templates.length" class="empty-state">
      <div class="empty-icon">🖌️</div>
      <p>尚无模板，前往工作台创建</p>
    </div>
    <div v-else class="grid">
      <el-card v-for="t in templates" :key="t.id" class="card" shadow="hover" @click="$router.push('/template/'+t.id)">
        <template #header>
          <div class="card-header">
            <span class="card-title">{{ t.name }}</span>
            <span class="panel-count">{{ t.modules?.length || 0 }} 面板</span>
          </div>
        </template>
        <p class="prompt-preview">{{ t.positive?.slice(0, 120) || '暂无内容' }}<span v-if="t.positive?.length > 120" class="ellipsis">…</span></p>
        <div class="card-seal">prompt</div>
      </el-card>
    </div>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import { fetchTemplates } from '../api/templates'
const search = ref('')
const templates = ref([])
async function load() {
  const { data } = await fetchTemplates({ search: search.value || undefined })
  templates.value = data.data.items
}
onMounted(load)
</script>
<style scoped>
.home-page { padding: 24px; max-width: 1400px; margin: 0 auto; }
.hero { text-align: center; padding: 48px 0 40px; position: relative; }
.hero-badge {
  display: inline-block;
  font-family: 'ZCOOL XiaoWei', serif;
  font-size: 12px;
  color: #c9a84c;
  letter-spacing: 4px;
  padding: 4px 16px;
  border: 1px solid rgba(201,168,76,0.3);
  border-radius: 2px;
  margin-bottom: 16px;
}
.hero h1 {
  font-size: 36px;
  color: #2c2416;
  font-weight: 700;
  letter-spacing: 6px;
  margin-bottom: 12px;
  font-family: 'ZCOOL XiaoWei', serif;
}
.hero-sub { color: #6b5d4d; font-size: 15px; letter-spacing: 2px; }
.hero-brush {
  width: 120px;
  height: 3px;
  background: linear-gradient(90deg, transparent, #c43a31, transparent);
  margin: 24px auto 0;
  border-radius: 2px;
}
.toolbar { display: flex; gap: 16px; margin-bottom: 24px; justify-content: center; }
.empty-state { text-align: center; padding: 80px 0; color: #b09f84; }
.empty-icon { font-size: 48px; margin-bottom: 12px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 16px; }
.card { cursor: pointer; position: relative; overflow: hidden; }
.card:hover { border-color: #c9a84c !important; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.card-title { font-weight: 600; color: #2c2416; font-size: 14px; }
.prompt-preview { color: #6b5d4d; font-size: 13px; line-height: 1.7; }
.ellipsis { color: #c43a31; }
.panel-count { color: #c43a31; font-size: 12px; font-weight: 600; }
.card-seal {
  position: absolute;
  bottom: 8px;
  right: 12px;
  font-family: 'ZCOOL XiaoWei', serif;
  font-size: 11px;
  color: rgba(201,168,76,0.25);
  letter-spacing: 1px;
  transform: rotate(-5deg);
}
</style>
