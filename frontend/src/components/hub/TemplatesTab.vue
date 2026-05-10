<template>
  <div class="templates-tab">
    <div class="tab-toolbar">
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
import { fetchTemplates } from '../../api/templates'
const search = ref('')
const templates = ref([])
async function load() {
  const { data } = await fetchTemplates({ search: search.value || undefined })
  templates.value = data.data.items
}
onMounted(load)
</script>
<style scoped>
.tab-toolbar { display: flex; gap: 16px; margin-bottom: 24px; align-items: center; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 16px; }
.card { cursor: pointer; position: relative; overflow: hidden; }
.card:hover { border-color: #c9a84c !important; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.card-title { font-weight: 600; color: #2c2416; font-size: 14px; }
.prompt-preview { color: #6b5d4d; font-size: 13px; line-height: 1.7; }
.ellipsis { color: #c43a31; }
.panel-count { color: #c43a31; font-size: 12px; font-weight: 600; }
.card-seal {
  position: absolute; bottom: 8px; right: 12px;
  font-family: 'ZCOOL XiaoWei', serif; font-size: 11px;
  color: rgba(201,168,76,0.25); letter-spacing: 1px; transform: rotate(-5deg);
}
.empty-state { text-align: center; padding: 60px 0; color: #b09f84; }
.empty-icon { font-size: 48px; margin-bottom: 12px; }
</style>
