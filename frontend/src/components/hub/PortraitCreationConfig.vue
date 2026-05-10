<template>
  <div class="mode-config">
    <div class="config-row">
      <label class="config-label">选择人物</label>
      <el-select v-model="selectedId" clearable placeholder="选择一张人物卡..." style="width:100%">
        <el-option v-for="c in cards" :key="c.id" :label="c.name" :value="c.id" />
      </el-select>
    </div>
    <div class="config-row">
      <label class="config-label">风格</label>
      <el-select v-model="style" clearable placeholder="选择风格..." style="width:100%">
        <el-option v-for="s in styleOptions" :key="s" :label="s" :value="s" />
      </el-select>
    </div>
    <div class="config-row">
      <label class="config-label">姿势</label>
      <el-select v-model="pose" clearable placeholder="选择姿势..." style="width:100%">
        <el-option v-for="p in poseOptions" :key="p" :label="p" :value="p" />
      </el-select>
    </div>
    <div class="config-row">
      <label class="config-label">构图</label>
      <el-select v-model="composition" clearable placeholder="选择构图..." style="width:100%">
        <el-option v-for="c in compositionOptions" :key="c" :label="c" :value="c" />
      </el-select>
    </div>
  </div>
</template>
<script setup>
import { ref, watch, onMounted } from 'vue'
import { listCharacterCards } from '../../api/characterCards'

const emit = defineEmits(['compose'])

const cards = ref([])
const selectedId = ref(null)
const style = ref('')
const pose = ref('')
const composition = ref('')

const styleOptions = ['水墨风', '厚涂风', '赛博朋克', '日系二次元', '写实摄影', '油画风', '国潮插画', '水彩风']
const poseOptions = ['站立', '坐姿', '侧身', '回眸', '奔跑', '跳跃', '托腮', '持物']
const compositionOptions = ['中心构图', '三分法', '对角线', '框架构图', '引导线', '对称构图', '特写', '远景']

onMounted(async () => {
  try {
    const { data } = await listCharacterCards()
    cards.value = data.data.items || []
  } catch { cards.value = [] }
})

function emitCompose() {
  if (!selectedId.value) return
  emit('compose', {
    mode: '人像创作',
    asset_ids: [selectedId.value],
    style: style.value,
    pose: pose.value,
    composition: composition.value,
  })
}
watch([selectedId, style, pose, composition], emitCompose)
</script>
<style scoped>
.config-row { margin-bottom: 14px; }
.config-label { display: block; font-size: 12px; color: #c43a31; font-weight: 600; margin-bottom: 4px; font-family: 'ZCOOL XiaoWei', serif; letter-spacing: 1px; }
</style>
