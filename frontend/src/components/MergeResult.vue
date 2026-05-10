<template>
  <div class="mr" v-if="result">
    <div class="mr-header">
      <h4>生成结果</h4>
      <el-button type="success" size="small" @click="copy">📋 复制</el-button>
    </div>
    <div class="box"><code>{{ result.full_prompt }}</code></div>
    <el-button size="small" class="save-btn" @click="saveTemplate">💾 保存为模板</el-button>
  </div>
</template>
<script setup>
import { ElMessage } from 'element-plus'
import { createTemplate } from '../api/templates'
const $p = defineProps({ result: Object })
const $e = defineEmits(['saved'])
async function copy() {
  await navigator.clipboard.writeText($p.result.full_prompt)
  ElMessage.success('已复制')
}
async function saveTemplate() {
  await createTemplate({
    name: '模板 ' + new Date().toLocaleString(),
    modules: $p.result.positive,
    positive: $p.result.full_prompt,
    negative: $p.result.negative,
  })
  ElMessage.success('已保存')
  $e('saved')
}
</script>
<style scoped>
.mr { margin-top: 16px; background: #fefcf7; border: 1px solid #e5dbcd; padding: 16px; border-radius: 8px; }
.mr-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.mr-header h4 { font-size: 14px; color: #2c2416; font-weight: 600; }
.box { background: #f5efe4; padding: 12px; border-radius: 6px; font-size: 13px; margin-bottom: 12px; border: 1px solid #ece4d5; }
.box code { white-space: pre-wrap; word-break: break-all; color: #2c2416; }
.save-btn { color: #6b5d4d; }
</style>
