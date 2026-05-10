<template>
  <div class="modules-page">
    <div class="page-header">
      <div class="page-title-wrap">
        <h2 class="page-title">素材管理</h2>
        <span class="page-subtitle">素材库 · {{ total }} 条</span>
      </div>
      <div class="toolbar">
        <el-input v-model="search" placeholder="搜索素材..." clearable style="width:260px" @input="load" />
        <el-button type="primary" @click="openCreate">+ 新增素材</el-button>
      </div>
    </div>
    <div class="modules-body">
      <!-- Left: 素材列表 -->
      <div class="modules-main">
        <CategoryTabs v-model="activeCat" />
        <SubcategoryTabs v-if="hasSub" :category="activeCat" v-model="activeSub" />
        <div v-if="!items.length" class="empty-state">
          <div class="empty-icon">🎋</div>
          <p>暂无素材</p>
        </div>
        <div v-else class="grid">
          <ModuleCard v-for="m in items" :key="m.id" :module="m" :selected="!!selectedIds[m.id]" @select="onSelectModule" @edit="openEdit" @delete="onDeleteModule" />
        </div>
        <el-pagination v-if="total > 24" v-model:current-page="page" :page-size="24" :total="total" layout="prev, pager, next" @change="load" style="margin-top:24px;justify-content:center" />
      </div>
      <!-- Right: 标签工作台 -->
      <div class="modules-side">
        <div class="side-card">
          <div class="side-card-header">
            <span class="side-card-icon">🏷️</span>
            <span class="side-card-title">标签工作台</span>
            <span v-if="hasSelection" class="side-card-clear" @click="clearAll">清空</span>
            <span v-if="hasSelection" class="side-card-badge">{{ totalSelected }}</span>
          </div>
          <p class="side-card-desc">点击素材卡片自动加入标签</p>

          <!-- Tag groups -->
          <div v-if="hasSelection" class="tag-groups">
            <div v-for="g in tagGroups" :key="g.category" class="tag-group">
              <div class="tag-group-header">
                <span class="tag-group-label">{{ g.label }}</span>
                <span class="tag-group-count">{{ g.total }} 项</span>
              </div>
              <div class="tag-group-tags">
                <span v-for="[tag, cnt] in g.tags" :key="tag" class="tag-item">
                  <span class="tag-item-name">{{ tag }}</span>
                  <sup v-if="cnt > 1" class="tag-item-count">{{ cnt }}</sup>
                  <span class="tag-item-close" @click.stop="removeSingleTag(g.category, tag)">×</span>
                </span>
              </div>
            </div>
          </div>
          <div v-else class="empty-tags">
            <p>点击左侧素材卡片，自动提取标签</p>
          </div>

          <div class="side-divider" />
          <el-button type="primary" size="large" @click="doMerge" :loading="merging" :disabled="!hasSelection" class="merge-btn">🚀 合并生成 Prompt</el-button>
          <MergeResult v-if="result" :result="result" @saved="onSaved" />
        </div>
      </div>
    </div>
    <ModuleForm v-model:visible="formVisible" :module="editTarget" @saved="load" />
  </div>
</template>
<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { fetchModules, deleteModule } from '../api/modules'
import { mergeByTags } from '../api/workbench'
import CategoryTabs from '../components/CategoryTabs.vue'
import SubcategoryTabs from '../components/SubcategoryTabs.vue'
import ModuleCard from '../components/ModuleCard.vue'
import ModuleForm from '../components/ModuleForm.vue'
import MergeResult from '../components/MergeResult.vue'
import { ElMessage } from 'element-plus'

const MULTI_CATS = ['clothing', 'details', 'composition']
const search = ref(''), activeCat = ref(''), activeSub = ref(''), page = ref(1)
const items = ref([]), total = ref(0), formVisible = ref(false), editTarget = ref(null)
const hasSub = computed(() => MULTI_CATS.includes(activeCat.value))

// ── Tag workbench state ──
const selectedIds = reactive({})            // moduleId → true
const moduleMeta = reactive({})              // moduleId → { category, tags[] }
const selectedTagData = reactive({})         // category → { tagName: count }
const categoryOrder = ref([])                // ordered categories, most recent first
const merging = ref(false)
const result = ref(null)

const catLabels = {
  styles: '风格质感', characters: '主体人物', expressions: '人物表情',
  clothing: '穿搭配饰', details: '细节质感', props: '道具物品',
  poses: '动作姿态', composition: '构图空间', scenes: '场景环境', lighting: '光影色调',
}

const tagGroups = computed(() =>
  categoryOrder.value
    .filter(cat => selectedTagData[cat] && Object.keys(selectedTagData[cat]).length)
    .map(cat => ({
      category: cat,
      label: catLabels[cat] || cat,
      tags: Object.entries(selectedTagData[cat]),
      total: Object.values(selectedTagData[cat]).reduce((s, c) => s + c, 0),
    }))
)
const hasSelection = computed(() => tagGroups.value.length > 0)
const totalSelected = computed(() =>
  tagGroups.value.reduce((s, g) => s + g.total, 0)
)

// ── Module selection ──
function onSelectModule(m) {
  if (selectedIds[m.id]) { deselectModule(m) }
  else { selectModule(m) }
}
function selectModule(m) {
  selectedIds[m.id] = true
  moduleMeta[m.id] = { category: m.category, tags: m.tags || [] }
  addTags(m.category, m.tags || [])
  moveCategoryToFront(m.category)
}
function deselectModule(m) {
  delete selectedIds[m.id]
  const meta = moduleMeta[m.id]
  if (meta) {
    removeTags(meta.category, meta.tags)
    delete moduleMeta[m.id]
    if (!selectedTagData[meta.category] || !Object.keys(selectedTagData[meta.category]).length) {
      delete selectedTagData[meta.category]
      categoryOrder.value = categoryOrder.value.filter(c => c !== meta.category)
    }
  }
}
function addTags(cat, tags) {
  if (!selectedTagData[cat]) selectedTagData[cat] = reactive({})
  for (const tag of tags) {
    selectedTagData[cat][tag] = (selectedTagData[cat][tag] || 0) + 1
  }
}
function removeTags(cat, tags) {
  const catTags = selectedTagData[cat]
  if (!catTags) return
  for (const tag of tags) {
    if (catTags[tag] > 1) catTags[tag]--
    else delete catTags[tag]
  }
}
function moveCategoryToFront(cat) {
  categoryOrder.value = [cat, ...categoryOrder.value.filter(c => c !== cat)]
}

// ── Single tag remove / clear all ──
function removeSingleTag(category, tagName) {
  const toRemove = []
  for (const [id, meta] of Object.entries(moduleMeta)) {
    if (meta.category === category && meta.tags.includes(tagName)) {
      toRemove.push(Number(id))
    }
  }
  for (const id of toRemove) {
    delete selectedIds[id]
    deselectModule({ id, ...moduleMeta[id] })
  }
}
function clearAll() {
  for (const id of Object.keys(selectedIds)) delete selectedIds[id]
  for (const cat of Object.keys(selectedTagData)) delete selectedTagData[cat]
  for (const id of Object.keys(moduleMeta)) delete moduleMeta[id]
  categoryOrder.value = []
  result.value = null
}

// ── Data loading ──
async function load() {
  const params = { page: page.value, page_size: 24 }
  if (activeCat.value) params.category = activeCat.value
  if (activeSub.value) params.subcategory = activeSub.value
  if (search.value) params.search = search.value
  try {
    const { data } = await fetchModules(params)
    items.value = data.data.items; total.value = data.data.total
  } catch { /* ignore */ }
}
function openCreate() { editTarget.value = null; formVisible.value = true }
function openEdit(m) { editTarget.value = m; formVisible.value = true }
async function onDeleteModule(id) {
  await deleteModule(id)
  // Clean up workbench if this module was selected
  if (selectedIds[id]) {
    const meta = moduleMeta[id]
    if (meta) {
      removeTags(meta.category, meta.tags)
      delete moduleMeta[id]
      if (selectedTagData[meta.category] && !Object.keys(selectedTagData[meta.category]).length) {
        delete selectedTagData[meta.category]
        categoryOrder.value = categoryOrder.value.filter(c => c !== meta.category)
      }
    }
    delete selectedIds[id]
  }
  ElMessage.success('已删除')
  load()
}
watch([activeCat, activeSub], () => { page.value = 1; load() })
watch(activeCat, () => { activeSub.value = '' })

// ── Merge ──
async function doMerge() {
  if (!hasSelection.value) { ElMessage.warning('请先点击素材选择标签'); return }
  merging.value = true
  try {
    const selections = tagGroups.value.flatMap(g =>
      g.tags.map(([tag]) => ({ tag, category: g.category, subcategory: null }))
    )
    const { data } = await mergeByTags(selections)
    result.value = data.data
    ElMessage.success('合并成功')
  } catch (e) { ElMessage.error('合并失败：' + (e.response?.data?.detail || e.message)) }
  merging.value = false
}
function onSaved() { result.value = null }

onMounted(load)
</script>
<style scoped>
.modules-page { padding: 24px; max-width: 1400px; margin: 0 auto; }
.page-header { display: flex; justify-content: space-between; align-items: flex-end; margin-bottom: 20px; }
.page-title-wrap { display: flex; align-items: baseline; gap: 12px; }
.page-title { font-size: 22px; color: #2c2416; font-weight: 700; font-family: 'ZCOOL XiaoWei', serif; letter-spacing: 2px; }
.page-subtitle { font-size: 13px; color: #b09f84; }
.toolbar { display: flex; gap: 12px; align-items: center; }
.empty-state { text-align: center; padding: 80px 0; color: #b09f84; }
.empty-icon { font-size: 48px; margin-bottom: 12px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; margin: 16px 0; }

/* Two-column layout */
.modules-body { display: flex; gap: 24px; align-items: flex-start; }
.modules-main { flex: 1; min-width: 0; }
.modules-side { width: 340px; flex-shrink: 0; }

/* Side card */
.side-card {
  background: #fefcf7;
  border: 1px solid #e5dbcd;
  border-radius: 10px;
  padding: 20px;
  position: sticky;
  top: 24px;
}
.side-card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}
.side-card-icon { font-size: 18px; }
.side-card-title {
  font-size: 15px;
  font-weight: 700;
  color: #2c2416;
  font-family: 'ZCOOL XiaoWei', serif;
  letter-spacing: 1px;
}
.side-card-badge {
  margin-left: auto;
  background: #c43a31;
  color: #f7f2e9;
  font-size: 11px;
  font-weight: 600;
  min-width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
  padding: 0 6px;
}
.side-card-clear {
  font-size: 11px;
  color: #b09f84;
  cursor: pointer;
  margin-left: auto;
  margin-right: 8px;
  transition: color 0.2s;
}
.side-card-clear:hover { color: #c43a31; }
.side-card-desc { font-size: 12px; color: #b09f84; margin: 0 0 14px 0; line-height: 1.5; }
.side-divider { height: 1px; background: #ece4d5; margin: 14px 0; }

/* Tag groups */
.tag-groups { max-height: 380px; overflow-y: auto; }
.tag-groups::-webkit-scrollbar { width: 4px; }
.tag-groups::-webkit-scrollbar-thumb { background: #e5dbcd; border-radius: 2px; }
.tag-group + .tag-group { margin-top: 12px; padding-top: 12px; border-top: 1px solid #f0e8d9; }
.tag-group-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.tag-group-label { font-size: 12px; font-weight: 600; color: #2c2416; }
.tag-group-count { font-size: 11px; color: #b09f84; }
.tag-group-tags { display: flex; flex-wrap: wrap; gap: 4px; }
.tag-item {
  display: inline-flex;
  align-items: baseline;
  gap: 2px;
  background: #ece4d5;
  color: #2c2416;
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 3px;
  line-height: 1.6;
}
.tag-item-name { max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tag-item-count {
  color: #c43a31;
  font-weight: 700;
  font-size: 10px;
}
.tag-item-close {
  margin-left: 2px;
  font-size: 12px;
  line-height: 1;
  color: #b09f84;
  cursor: pointer;
  transition: color 0.15s;
}
.tag-item-close:hover { color: #c43a31; }

.empty-tags { text-align: center; padding: 24px 16px; }
.empty-tags p { color: #c9b99e; font-size: 13px; margin: 0; }

.merge-btn { margin-top: 14px; width: 100%; }

/* Responsive */
@media (max-width: 960px) {
  .modules-body { flex-direction: column; }
  .modules-side { width: 100%; }
  .side-card { position: static; }
}
</style>
