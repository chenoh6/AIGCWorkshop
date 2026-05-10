<template>
  <div class="mode-config">
    <div class="config-row">
      <label class="config-label">资产类型</label>
      <el-radio-group v-model="genreFilter" size="small">
        <el-radio-button value="landscape">风景</el-radio-button>
        <el-radio-button value="commercial">商业设计</el-radio-button>
      </el-radio-group>
    </div>

    <div v-if="assets.length" class="asset-grid">
      <div v-for="a in assets" :key="a.id" class="asset-item"
           :class="{ selected: selectedIds.has(a.id) }" @click="toggle(a.id)">
        <img v-if="a.source_url" :src="a.source_url" :alt="a.name" />
        <div v-else class="asset-placeholder">🖼️</div>
        <span class="asset-name">{{ a.name }}</span>
      </div>
    </div>
    <div v-else class="no-assets">暂无该类型资产</div>

    <div class="config-row" style="margin-top:14px">
      <label class="config-label">构图规则</label>
      <el-select v-model="composition" clearable placeholder="选择构图..." style="width:100%">
        <el-option v-for="c in compositionOptions" :key="c" :label="c" :value="c" />
      </el-select>
    </div>
  </div>
</template>
<script setup>
import { ref, watch, onMounted } from 'vue'
import { listAssets } from '../../api/assets'

const emit = defineEmits(['compose'])

const genreFilter = ref('landscape')
const assets = ref([])
const selectedIds = ref(new Set())
const composition = ref('')

const compositionOptions = ['中心构图', '三分法', '对角线', '框架构图', '引导线', '对称构图', '特写', '远景']

async function loadAssets() {
  try {
    const { data } = await listAssets({ genre: genreFilter.value, page_size: 100 })
    assets.value = data.data.items || []
  } catch { assets.value = [] }
}

function toggle(id) {
  const s = new Set(selectedIds.value)
  if (s.has(id)) s.delete(id); else s.add(id)
  selectedIds.value = s
  emitCompose()
}

function emitCompose() {
  emit('compose', {
    mode: '场景创作',
    asset_ids: [...selectedIds.value],
    composition: composition.value,
  })
}

watch(genreFilter, () => { selectedIds.value = new Set(); loadAssets() })
watch(composition, emitCompose)
onMounted(loadAssets)
</script>
<style scoped>
.config-row { margin-bottom: 14px; }
.config-label { display: block; font-size: 12px; color: #c43a31; font-weight: 600; margin-bottom: 4px; font-family: 'ZCOOL XiaoWei', serif; letter-spacing: 1px; }
.asset-grid { display: flex; flex-wrap: wrap; gap: 8px; max-height: 240px; overflow-y: auto; padding: 4px 0; }
.asset-item {
  width: 110px; padding: 6px; border: 2px solid #e5dbcd; border-radius: 6px;
  cursor: pointer; text-align: center; background: #fefcf7; transition: all 0.2s;
}
.asset-item:hover { border-color: #c9a84c; }
.asset-item.selected { border-color: #c43a31; background: #fdf6f0; }
.asset-item img { width: 96px; height: 72px; object-fit: cover; border-radius: 4px; }
.asset-placeholder { width: 96px; height: 72px; display: flex; align-items: center; justify-content: center; font-size: 24px; background: #f5efe4; border-radius: 4px; }
.asset-name { display: block; font-size: 10px; color: #2c2416; margin-top: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.no-assets { color: #b09f84; font-size: 13px; padding: 20px; text-align: center; }
</style>
