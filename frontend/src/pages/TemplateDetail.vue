<template>
  <div class="td" v-if="t">
    <div class="td-nav">
      <el-button text @click="$router.push('/')" class="back-btn">← 返回首页</el-button>
      <span class="td-title">{{ t.name }}</span>
    </div>
    <div class="td-divider"></div>
    <div class="two-col">
      <div class="left">
        <h3 class="col-title">Prompt 面板</h3>
        <el-card v-for="(m,i) in t.modules" :key="i" class="mod-card">
          <el-tag size="small" class="mod-cat-tag">{{ m.category }}{{ m.subcategory ? '/'+m.subcategory : '' }}</el-tag>
          <p class="mod-content">{{ m.content }}</p>
        </el-card>
      </div>
      <div class="right">
        <h3 class="col-title">完整 Prompt</h3>
        <div class="box"><code>{{ t.positive }}</code></div>
        <h3 class="col-title" style="margin-top:20px;">Negative</h3>
        <div class="box"><code>{{ t.negative }}</code></div>
        <el-button type="success" class="copy-btn" @click="copy">📋 复制 Prompt</el-button>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { fetchTemplate } from '../api/templates'
import { ElMessage } from 'element-plus'
const route = useRoute()
const t = ref(null)
async function copy() {
  await navigator.clipboard.writeText(t.value.positive)
  ElMessage.success('已复制')
}
onMounted(async () => { const { data } = await fetchTemplate(route.params.id); t.value = data.data })
</script>
<style scoped>
.td { padding: 24px; max-width: 1200px; margin: 0 auto; }
.td-nav { display: flex; align-items: center; gap: 16px; }
.back-btn { color: #6b5d4d; font-size: 13px; }
.back-btn:hover { color: #c43a31; }
.td-title { font-size: 20px; color: #2c2416; font-weight: 600; font-family: 'ZCOOL XiaoWei', serif; letter-spacing: 1px; }
.td-divider { height: 1px; background: linear-gradient(90deg, #e5dbcd, transparent); margin: 16px 0 24px; }
.two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
.col-title { font-size: 15px; color: #2c2416; font-weight: 600; margin-bottom: 12px; letter-spacing: 1px; }
.mod-card { margin-bottom: 8px; }
.mod-cat-tag { background: #2c2416 !important; color: #f7f2e9 !important; border: none !important; border-radius: 3px; }
.mod-content { margin-top: 6px; font-size: 13px; color: #2c2416; line-height: 1.6; }
.box { background: #f5efe4; padding: 16px; border-radius: 8px; font-size: 13px; word-break: break-all; border: 1px solid #ece4d5; }
.box code { white-space: pre-wrap; color: #2c2416; }
.copy-btn { margin-top: 12px; }
</style>
