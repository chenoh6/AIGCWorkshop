<template>
  <div class="generator-tab">
    <div class="mode-selector">
      <el-radio-group v-model="mode" size="large" class="mode-radios">
        <el-radio-button value="群像">👥 群像</el-radio-button>
        <el-radio-button value="人像创作">🧑 人像创作</el-radio-button>
        <el-radio-button value="场景创作">🌄 场景创作</el-radio-button>
      </el-radio-group>
    </div>

    <div class="gen-body">
      <div class="gen-config-panel">
        <GroupPortraitConfig v-if="mode === '群像'" @compose="onConfigChange" ref="groupConfig" />
        <PortraitCreationConfig v-else-if="mode === '人像创作'" @compose="onConfigChange" />
        <SceneCreationConfig v-else-if="mode === '场景创作'" @compose="onConfigChange" />
      </div>

      <div class="gen-result-panel">
        <div class="result-header">
          <span class="result-title">生成 Prompt</span>
          <el-button v-if="resultPrompt" size="small" @click="copyPrompt">📋 复制</el-button>
        </div>
        <el-input v-model="resultPrompt" type="textarea" :rows="6" readonly
          placeholder="配置参数后自动生成..." class="result-textarea" />
        <div v-if="resultPrompt" class="result-actions">
          <el-button type="primary" @click="copyPrompt">📋 复制 Prompt</el-button>
          <el-button @click="resultPrompt = ''">清空</el-button>
        </div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, markRaw } from 'vue'
import { composePrompt } from '../../api/generator'
import { ElMessage } from 'element-plus'
import GroupPortraitConfig from './GroupPortraitConfig.vue'
import PortraitCreationConfig from './PortraitCreationConfig.vue'
import SceneCreationConfig from './SceneCreationConfig.vue'

const mode = ref('群像')
const resultPrompt = ref('')
const configData = ref(null)
const groupConfig = ref(null)

async function onConfigChange(data) {
  configData.value = data
  if (!data.asset_ids || !data.asset_ids.length) return
  try {
    const { data: res } = await composePrompt(data)
    resultPrompt.value = res.data.prompt
  } catch {
    resultPrompt.value = ''
  }
}

async function copyPrompt() {
  if (!resultPrompt.value) return
  try {
    await navigator.clipboard.writeText(resultPrompt.value)
    ElMessage.success('已复制')
  } catch {
    ElMessage.error('复制失败')
  }
}
</script>
<style scoped>
.mode-selector { text-align: center; margin-bottom: 24px; }
.mode-radios .el-radio-button__original-radio:checked + .el-radio-button__inner { background: #c43a31; border-color: #c43a31; }
.gen-body { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
.gen-config-panel { background: #fefcf7; border: 1px solid #e5dbcd; border-radius: 8px; padding: 20px; min-height: 300px; }
.gen-result-panel { background: #fefcf7; border: 1px solid #e5dbcd; border-radius: 8px; padding: 20px; display: flex; flex-direction: column; }
.result-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.result-title { font-size: 14px; color: #2c2416; font-weight: 600; font-family: 'ZCOOL XiaoWei', serif; }
.result-textarea { flex: 1; }
.result-textarea :deep(.el-textarea__inner) { background: #f5efe4; color: #2c2416; font-size: 13px; }
.result-actions { display: flex; gap: 8px; margin-top: 12px; }
@media (max-width: 800px) { .gen-body { grid-template-columns: 1fr; } }
</style>
