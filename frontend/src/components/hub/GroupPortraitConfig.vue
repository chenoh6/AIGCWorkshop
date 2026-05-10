<template>
  <div class="mode-config">
    <p class="config-desc">自动从人物卡中随机调取三名角色，前置引导词「三个人共同出镜」</p>

    <div class="selected-cards">
      <div v-if="!selectedCards.length" class="no-cards">点击「随机选取」选择 3 张人物卡</div>
      <div v-else class="mini-cards">
        <div v-for="c in selectedCards" :key="c.id" class="mini-card">
          <img v-if="c.image_url" :src="c.image_url" :alt="c.name" />
          <div v-else class="mini-placeholder">🎴</div>
          <span class="mini-name">{{ c.name }}</span>
        </div>
      </div>
    </div>

    <div class="config-actions">
      <el-button @click="pickRandom" :disabled="!allCards.length">🎲 随机选取</el-button>
      <el-select v-model="composition" clearable placeholder="构图规则" size="small" style="width:160px">
        <el-option v-for="c in compositionOptions" :key="c" :label="c" :value="c" />
      </el-select>
    </div>
  </div>
</template>
<script setup>
import { ref, watch, onMounted } from 'vue'
import { listCharacterCards } from '../../api/characterCards'

const emit = defineEmits(['compose'])
const allCards = ref([])
const selectedCards = ref([])
const composition = ref('')

const compositionOptions = ['中心构图', '三分法', '对角线', '框架构图', '引导线', '对称构图', '前后排列', '三角站位']

onMounted(async () => {
  try {
    const { data } = await listCharacterCards()
    allCards.value = data.data.items || []
  } catch { allCards.value = [] }
})

function pickRandom() {
  const pool = [...allCards.value]
  const picked = []
  for (let i = 0; i < 3 && pool.length; i++) {
    const idx = Math.floor(Math.random() * pool.length)
    picked.push(pool.splice(idx, 1)[0])
  }
  selectedCards.value = picked
  emit('compose', {
    mode: '群像',
    asset_ids: picked.map(c => c.id),
    composition: composition.value,
  })
}

watch(composition, () => {
  if (selectedCards.value.length) {
    emit('compose', {
      mode: '群像',
      asset_ids: selectedCards.value.map(c => c.id),
      composition: composition.value,
    })
  }
})
</script>
<style scoped>
.config-desc { color: #6b5d4d; font-size: 13px; margin-bottom: 16px; }
.selected-cards { min-height: 80px; margin-bottom: 16px; }
.no-cards { color: #b09f84; font-size: 13px; padding: 20px; text-align: center; border: 1px dashed #e5dbcd; border-radius: 6px; }
.mini-cards { display: flex; gap: 12px; justify-content: center; }
.mini-card { width: 120px; text-align: center; }
.mini-card img { width: 100px; height: 100px; object-fit: cover; border-radius: 6px; border: 2px solid #e5dbcd; }
.mini-placeholder { width: 100px; height: 100px; display: flex; align-items: center; justify-content: center; font-size: 32px; background: #f5efe4; border-radius: 6px; }
.mini-name { display: block; font-size: 11px; color: #2c2416; margin-top: 4px; }
.config-actions { display: flex; gap: 12px; align-items: center; }
</style>
