<template>
  <div class="characters-tab">
    <div class="tab-header">
      <h3 class="tab-title">人物卡</h3>
      <el-button type="primary" size="small" @click="openExtractDialog">
        📥 从资产提取
      </el-button>
    </div>

    <div v-if="loading" class="loading-state">加载中...</div>
    <div v-else-if="!cards.length" class="empty-state">
      <div class="empty-icon">🎴</div>
      <p>暂无人物卡，点击「从资产提取」从已有资产中创建</p>
    </div>
    <div v-else class="card-grid">
      <CharacterCardPack v-for="c in cards" :key="c.id" :card="c"
        @click.stop @dblclick="confirmDelete(c)" />
    </div>

    <!-- Extract Dialog -->
    <el-dialog v-model="extractVisible" title="从资产提取人物卡" width="700px">
      <div v-if="!availableAssets.length" class="empty-state" style="padding:30px">
        <p>无可提取的资产（所有资产已有人物卡或无人物资产）</p>
      </div>
      <el-table v-else :data="availableAssets" style="width:100%" @selection-change="sel => selectedAssetIds = sel.map(s => s.id)">
        <el-table-column type="selection" width="40" />
        <el-table-column prop="name" label="资产名称" min-width="140" />
        <el-table-column prop="genre" label="体裁" width="80" />
        <el-table-column label="标签" min-width="120">
          <template #default="{ row }">
            <el-tag v-for="t in row.tags" :key="t.id" size="small">{{ t.name }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="extractVisible = false">取消</el-button>
        <el-button type="primary" :disabled="!selectedAssetIds.length" :loading="extracting" @click="doExtract">
          提取 ({{ selectedAssetIds.length }})
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import { listCharacterCards, extractCharacterCard, deleteCharacterCard } from '../../api/characterCards'
import { listAssets } from '../../api/assets'
import { ElMessage, ElMessageBox } from 'element-plus'
import CharacterCardPack from './CharacterCardPack.vue'

const cards = ref([])
const loading = ref(false)
const extractVisible = ref(false)
const availableAssets = ref([])
const selectedAssetIds = ref([])
const extracting = ref(false)

async function loadCards() {
  loading.value = true
  try {
    const { data } = await listCharacterCards()
    cards.value = data.data.items
  } catch { cards.value = [] }
  loading.value = false
}

async function openExtractDialog() {
  extractVisible.value = true
  selectedAssetIds.value = []
  try {
    const { data } = await listAssets({ page_size: 200 })
    // Filter out assets that already have character cards
    const existingIds = new Set(cards.value.map(c => c.asset_id))
    availableAssets.value = (data.data.items || []).filter(a => !existingIds.has(a.id))
  } catch { availableAssets.value = [] }
}

async function doExtract() {
  if (!selectedAssetIds.value.length) return
  extracting.value = true
  let count = 0
  for (const id of selectedAssetIds.value) {
    try {
      await extractCharacterCard(id)
      count++
    } catch { /* skip */ }
  }
  extracting.value = false
  extractVisible.value = false
  ElMessage.success(`成功提取 ${count} 张人物卡`)
  await loadCards()
}

async function confirmDelete(card) {
  try {
    await ElMessageBox.confirm(`删除人物卡「${card.name}」?`, '确认', { type: 'warning' })
    await deleteCharacterCard(card.id)
    ElMessage.success('已删除')
    await loadCards()
  } catch { /* cancelled */ }
}

onMounted(loadCards)
</script>
<style scoped>
.tab-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; }
.tab-title { font-size: 16px; color: #2c2416; font-family: 'ZCOOL XiaoWei', serif; margin: 0; }
.card-grid { display: flex; flex-wrap: wrap; gap: 20px; justify-content: center; }
.loading-state, .empty-state { text-align: center; padding: 60px 0; color: #b09f84; }
.empty-icon { font-size: 48px; margin-bottom: 12px; }
</style>
