<template>
  <div class="asset-library">
    <div class="page-header">
      <div class="page-title-wrap">
        <h2 class="page-title">资产库</h2>
        <span class="page-subtitle">素材元素管理</span>
      </div>
    </div>

    <!-- Upload zone (inline, replaces separate image import) -->
    <div
      class="upload-zone-inline"
      :class="{ 'drag-over': dragging }"
      @dragenter.prevent="dragging = true"
      @dragover.prevent="dragging = true"
      @dragleave.prevent="dragging = false"
      @drop.prevent="handleDrop"
    >
      <input ref="fileInput" type="file" multiple accept="image/*" hidden @change="handleSelect" />
      <div class="upload-inner">
        <span class="upload-inner-icon">{{ dragging ? '📥' : '🖼️' }}</span>
        <span class="upload-inner-text">{{ dragging ? '松开上传' : '拖拽图片到此处，或' }}</span>
        <el-button size="small" @click.stop="$refs.fileInput.click()">选择文件</el-button>
        <span class="upload-inner-hint">支持 PNG / JPG / WebP</span>
      </div>
    </div>

    <!-- Toolbar -->
    <div class="toolbar">
      <el-button @click="showPromptImport = true">
        <span class="btn-icon">📥</span> Prompt 导入
      </el-button>
      <el-select v-model="tagFilter" clearable placeholder="按标签筛选" size="small" style="width:200px" @change="loadAll">
        <el-option v-for="t in allTags" :key="t.id" :label="t.name" :value="t.name" />
      </el-select>
      <span class="asset-count">共 {{ total }} 个资产 / {{ pendingCount }} 个待解析</span>
      <div v-if="uploading" class="uploading-badge">上传中...</div>
    </div>

    <!-- Genre filter tabs -->
    <div class="genre-tabs">
      <span
        v-for="g in genreOptions"
        :key="g.key"
        class="genre-tab"
        :class="{ active: genreFilter === g.key }"
        @click="genreFilter = g.key; loadAll()"
      >{{ g.label }}</span>
    </div>

    <!-- Unified Grid -->
    <div v-if="gridItems.length" class="asset-grid">
      <div v-for="item in gridItems" :key="item._uid" class="asset-card"
           :class="{ pending: item._pending }" @click="openCard(item)">
        <div class="asset-img-wrap">
          <img :src="item._imgSrc" :alt="item._label" />
          <div v-if="item._pending" class="pending-badge">未解析</div>
          <div v-if="item._pending" class="pending-hover">
            <el-button size="small" @click.stop="openPendingAnalyze(item)">🤖 AI 解析</el-button>
          </div>
        </div>
        <div class="asset-info">
          <p class="asset-name">{{ item._label }}</p>
          <div v-if="item.tags && item.tags.length" class="asset-tags">
            <el-tag v-for="t in item.tags" :key="t.id" size="small">{{ t.name }}</el-tag>
          </div>
          <!-- badge on image, not needed here -->
          <div v-else-if="item.analysis_text" class="asset-text" :title="item.analysis_text">
            {{ item.analysis_text.substring(0, 80) }}{{ item.analysis_text.length > 80 ? '...' : '' }}
          </div>
          <div class="asset-actions" @click.stop>
            <template v-if="!item._pending">
              <el-button text size="small" @click="copyText(item.analysis_text)">📋 复制</el-button>
              <el-popconfirm title="确认删除?" confirm-button-text="确定" cancel-button-text="取消" @confirm="deleteAssetItem(item)">
                <template #reference>
                  <el-button text size="small" type="danger">删除</el-button>
                </template>
              </el-popconfirm>
            </template>
            <template v-else>
              <el-popconfirm title="确认删除?" confirm-button-text="确定" cancel-button-text="取消" @confirm="deletePendingImage(item)">
                <template #reference>
                  <el-button text size="small" type="danger">删除</el-button>
                </template>
              </el-popconfirm>
            </template>
          </div>
        </div>
      </div>
    </div>
    <div v-else-if="!uploading" class="empty-state">
      <p>暂无内容，拖拽图片到上方区域开始导入</p>
    </div>

<!-- ═══ Image Import Dialog (removed, integrated inline) ═══ -->

    <!-- ═══ Detail Dialog (pending image or asset) ═══ -->
    <el-dialog v-model="detailVisible" :title="detailTitle" width="860px" class="detail-dialog">
      <div v-if="detailImg" class="detail-body">
        <div class="detail-col-left">
          <div class="detail-img">
            <img :src="detailImg.image_url" :alt="detailImg.original_name" />
            <div v-if="detailImg.genre" class="detail-genre-badge">{{ genreLabel(detailImg.genre) }}</div>
          </div>
          <div v-if="!detailImg._pending && detailImg.version_num" class="version-info">
            v{{ detailImg.version_num || 1 }}
            <span v-if="detailImg.scenario"> · {{ detailImg.scenario }}</span>
            <span v-if="detailImg.scenario_confidence" class="conf-badge">可信度 {{ (detailImg.scenario_confidence * 100).toFixed(0) }}%</span>
          </div>
          <div class="detail-tags">
            <div class="tags-header">
              <span class="tags-title">🏷️ 标签</span>
              <el-button text size="small" @click="showTagInput = !showTagInput">+ 添加</el-button>
            </div>
            <div v-if="showTagInput" class="tag-input-row">
              <el-select v-model="tagInput" filterable allow-create default-first-option placeholder="输入或选择标签" size="small" style="flex:1" @change="handleCreateTag">
                <el-option v-for="t in availableTags" :key="t.id" :label="t.name" :value="t.name" />
              </el-select>
              <el-button size="small" type="primary" @click="handleCreateTag">确定</el-button>
            </div>
            <div v-if="detailImg.tags && detailImg.tags.length" class="tags-list">
              <el-tag v-for="t in detailImg.tags" :key="t.id" closable size="small" @close="removeTag(t.id)">{{ t.name }}</el-tag>
            </div>
            <div v-else class="tags-empty">暂无标签</div>
          </div>
        </div>
        <div class="detail-analysis">
          <!-- Pending: show analyze options -->
          <div v-if="detailImg._pending" class="no-analysis">
            <p class="no-analysis-icon">🔍</p>
            <p>尚未解析</p>
            <el-button type="primary" size="large" @click="analyzeWithAI" :loading="aiLoading" class="analyze-ai-btn">🤖 AI 智能解析</el-button>
          </div>
          <!-- Parsed asset: show editable grouped tags -->
          <div v-else-if="detailImg.analysis" class="analysis-section">
            <div class="tag-groups">
              <div v-for="group in tagGroups" :key="group.key" class="tag-group">
                <div class="group-header">{{ group.icon }} {{ group.label }}</div>
                <div class="group-items">
                  <div v-for="item in getGroupItems(group, detailImg.analysis)" :key="item.id" class="group-item">
                    <span class="item-label">{{ item.label }}</span>
                    <div class="item-value-wrap">
                      <template v-if="item.editing">
                        <el-input v-model="item.editValue" size="small" class="item-edit-input" @keyup.enter="saveGroupItem(item)" />
                        <el-button text size="small" type="primary" @click="saveGroupItem(item)">✔</el-button>
                        <el-button text size="small" @click="cancelGroupItem(item)">✖</el-button>
                      </template>
                      <template v-else>
                        <span class="item-value" :class="{ empty: !item.display }" @click="startEditGroupItem(item)">{{ item.display || '未识别' }}</span>
                        <button v-if="item.display" class="sub-copy" @click.stop="copyText(item.display)">📋</button>
                        <button class="sub-edit" @click.stop="startEditGroupItem(item)" title="编辑">✏️</button>
                      </template>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <!-- v2.0 场景详情折叠面板 -->
            <div v-if="detailImg.parse_result" class="v2-sections">
              <el-collapse>
                <el-collapse-item title="📖 场景详情" name="scenario">
                  <div class="scenario-detail">
                    <div v-for="(val, key) in scenarioFields" :key="key" class="sd-row">
                      <span class="sd-key">{{ key }}</span>
                      <span class="sd-val">{{ val || '—' }}</span>
                    </div>
                  </div>
                </el-collapse-item>
                <el-collapse-item title="⚙️ 生成参数" name="params">
                  <div class="scenario-detail">
                    <div v-for="(val, key) in genParamFields" :key="key" class="sd-row">
                      <span class="sd-key">{{ key }}</span>
                      <span class="sd-val">{{ val ?? '—' }}</span>
                    </div>
                  </div>
                </el-collapse-item>
                <el-collapse-item title="📝 原始提示词" name="prompt">
                  <div class="prompt-fields">
                    <label class="sd-key">Positive</label>
                    <el-input :model-value="detailImg.parse_result?.prompt?.positive || ''" type="textarea" :rows="2" readonly />
                    <label class="sd-key" style="margin-top:6px">Negative</label>
                    <el-input :model-value="detailImg.parse_result?.prompt?.negative || ''" type="textarea" :rows="2" readonly />
                  </div>
                </el-collapse-item>
                <el-collapse-item title="🎨 色彩/镜头/品质" name="meta">
                  <div class="scenario-detail">
                    <div v-for="(val, key) in metaFields" :key="key" class="sd-row">
                      <span class="sd-key">{{ key }}</span>
                      <span class="sd-val">{{ val || '—' }}</span>
                    </div>
                  </div>
                </el-collapse-item>
                <el-collapse-item v-if="detailImg.parse_result?.panels?.length" title="🖼️ 多面板内容" name="panels">
                  <div v-for="p in detailImg.parse_result.panels" :key="p.index" class="sd-row">
                    <span class="sd-key">格 {{ p.index }}</span>
                    <span class="sd-val">{{ p.content || p.dialogue || '—' }}</span>
                  </div>
                </el-collapse-item>
              </el-collapse>
            </div>

            <div class="full-prompt-bar">
              <el-button type="success" size="small" @click="copyText(detailImg.full_prompt)">📋 复制完整 Prompt</el-button>
            </div>
          </div>
        </div>
      </div>
    </el-dialog>

    <!-- ═══ Prompt Import Dialog ═══ -->
    <el-dialog v-model="showPromptImport" title="Prompt 导入" width="90%" max-width="900px" top="2vh" class="import-dialog">
      <el-tabs v-model="promptTab" class="pi-tabs">
        <el-tab-pane label="单条导入" name="single">
          <div class="pi-input-area">
            <label class="field-label">粘贴 Prompt 文本</label>
            <el-input v-model="piText" type="textarea" :rows="5" placeholder="粘贴完整 prompt 文本，AI 将自动识别并分类填充所有字段..." />
          </div>
          <div class="input-actions">
            <el-button type="primary" size="large" @click="doAnalyze" :loading="piLoading">🤖 AI 智能分析</el-button>
            <el-button type="success" size="large" @click="doSave" :loading="piSaving" :disabled="!piResult">💾 保存到素材库 + 模板</el-button>
          </div>
          <el-card v-if="piResult" class="pi-result-card">
            <template #header>
              <div class="pi-result-header">
                <span>分析结果</span>
                <el-tag :type="piResult.llm_used ? 'success' : 'warning'" size="small">
                  {{ piResult.llm_used ? 'AI 解析' : '关键词匹配（降级）' }}
                </el-tag>
              </div>
            </template>
            <div class="panels">
              <div v-for="cat in piCategories" :key="cat.key" class="panel">
                <div class="panel-label"><span class="panel-icon">{{ cat.icon }}</span>{{ cat.label }}</div>
                <div class="panel-content">
                  <template v-if="['clothing','details','composition'].includes(cat.key)">
                    <div v-for="(val, subkey) in piResult.analysis[cat.key]" :key="subkey" class="sub-row" :class="{ filled: val }">
                      <span class="sub-label">{{ piSubLabels[cat.key]?.[subkey] || subkey }}</span>
                      <span class="sub-val">{{ val || '—' }}</span>
                    </div>
                  </template>
                  <template v-else>
                    <span class="single-val" :class="{ empty: !piResult.analysis[cat.key] }">{{ piResult.analysis[cat.key] || '未识别' }}</span>
                  </template>
                </div>
              </div>
            </div>
            <el-divider />
            <div class="full-preview">
              <label>组合后的完整 prompt：</label>
              <el-input :model-value="piResult.full_prompt" type="textarea" :rows="2" readonly />
            </div>
          </el-card>
          <el-alert v-if="piSaved" :title="`已保存：模板「${piSaved.template.name}」+ ${piSaved.modules_created} 条素材`" type="success" :closable="true" show-icon style="margin-top:12px" />
        </el-tab-pane>
        <el-tab-pane label="批量导入" name="batch">
          <label class="field-label">每行一条 prompt 片段，或 JSON 格式</label>
          <el-input v-model="piBatchText" type="textarea" :rows="10" placeholder="每行一个 prompt 片段..." />
          <div class="input-actions">
            <el-button type="primary" size="large" @click="doBatchImport" :loading="piBatchLoading">🚀 批量导入（AI 自动分类）</el-button>
          </div>
          <el-card v-if="piBatchResult" class="pi-result-card">
            <template #header>
              <div class="pi-result-header">
                <span>导入结果</span>
                <el-tag type="success" size="small">成功 {{ piBatchResult.imported }} 条 / 跳过 {{ piBatchResult.skipped }} 条</el-tag>
              </div>
            </template>
            <el-table :data="piBatchResult.results" size="small" border max-height="300">
              <el-table-column label="#" prop="index" width="50" />
              <el-table-column label="来源" prop="input" min-width="200" show-overflow-tooltip />
              <el-table-column label="拆分段数" prop="modules_count" width="90" />
              <el-table-column label="模式" width="80">
                <template #default="{ row }">
                  <el-tag :type="row.llm_used ? 'success' : 'info'" size="mini">{{ row.llm_used ? 'AI' : '关键词' }}</el-tag>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </el-tab-pane>
      </el-tabs>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, reactive, onMounted } from 'vue'
import { listAssets, fetchAsset, deleteAsset, updateAssetAnalysis } from '../api/assets'
import { listTags, createTag } from '../api/tags'
import { fetchImages, uploadImages, deleteImage, analyzeImageWithAI } from '../api/gallery'
import { analyzePrompt, batchImport } from '../api/prompt'
import { ElMessage } from 'element-plus'

// ── Unified state ──
const gridItems = ref([])
const allTags = ref([])
const total = ref(0)
const pendingCount = ref(0)
const tagFilter = ref('')
const dragging = ref(false)
const uploading = ref(false)
const fileInput = ref(null)

// v2.0 genre filter
const genreFilter = ref('')
const genreOptions = [
  { key: '', label: '全部' },
  { key: 'anime', label: '动漫' },
  { key: 'portrait', label: '人像' },
  { key: 'landscape', label: '风景' },
  { key: 'commercial', label: '商业设计' },
  { key: 'illustration', label: '数字插画' },
  { key: 'reference', label: '参考图' },
]

async function loadAll() {
  try {
    const [gRes, aRes] = await Promise.all([
      fetchImages(),
      listAssets({ tag: tagFilter.value || '', genre: genreFilter.value || '' }),
    ])
    const galleryItems = (gRes.data?.data?.items || []).map(g => ({
      ...g, _pending: true, _uid: `g-${g.id}`,
      _imgSrc: g.image_url || '', _label: g.original_name || g.filename || '未命名',
    }))
    const assetItems = (aRes.data?.data?.items || []).map(a => ({
      ...a, _pending: false, _uid: `a-${a.id}`,
      _imgSrc: a.thumbnail || a.source_url || '', _label: a.name || '未命名',
    }))
    gridItems.value = [...galleryItems, ...assetItems]
    total.value = aRes.data?.data?.total || 0
    pendingCount.value = galleryItems.length
  } catch { gridItems.value = []; total.value = 0; pendingCount.value = 0 }
}

async function loadAllTags() {
  try { const { data } = await listTags(); allTags.value = data.data }
  catch { allTags.value = [] }
}

function copyText(text) {
  if (!text) return
  navigator.clipboard.writeText(text)
  ElMessage.success('已复制')
}

// ── Upload ──
async function handleDrop(e) {
  dragging.value = false
  const files = [...(e.dataTransfer?.files || [])].filter(f => f.type.startsWith('image/'))
  if (files.length) await doUpload(files)
}
async function handleSelect(e) {
  const files = [...(e.target.files || [])]
  if (files.length) await doUpload(files)
  e.target.value = ''
}
async function doUpload(files) {
  uploading.value = true
  try { await uploadImages(files); ElMessage.success(`已上传 ${files.length} 张`); await loadAll() }
  catch { ElMessage.error('上传失败') }
  uploading.value = false
}

// ── Detail dialog ──
const detailVisible = ref(false)
const detailImg = ref(null)
const aiLoading = ref(false)
const showTagInput = ref(false)
const tagInput = ref('')
const availableTags = ref([])
const editingAsset = ref(false)

const detailTitle = computed(() => {
  if (!detailImg.value) return ''
  return detailImg.value._pending ? `🔍 ${detailImg.value._label || '待解析'}` : `📦 ${detailImg.value._label || '资产详情'}`
})

async function openCard(item) {
  if (item._pending) {
    detailImg.value = { ...item, _id: item.id, image_url: item._imgSrc, original_name: item._label, analysis: null, parse_result: null }
    editingAsset.value = false
  } else {
    let analysis = null
    let parseResult = null
    // Fetch full asset detail for v2.0 fields
    try {
      const { data } = await fetchAsset(item.id)
      const assetData = data.data
      parseResult = assetData.parse_result || null
      if (assetData.region_coords) {
        try { analysis = JSON.parse(assetData.region_coords) } catch { analysis = null }
      }
      detailImg.value = {
        ...assetData, _id: assetData.id, _pending: false,
        image_url: assetData.source_url || item._imgSrc,
        original_name: assetData.name || item._label,
        _label: assetData.name || item._label,
        _imgSrc: assetData.source_url || item._imgSrc,
        analysis, full_prompt: assetData.analysis_text || '',
        parse_result: parseResult,
        genre: assetData.genre || '',
        storage_path: assetData.storage_path || '',
        version_num: assetData.version_num,
        version_seq: assetData.version_seq,
      }
    } catch {
      // Fallback: use item data directly
      if (item.region_coords) { try { analysis = JSON.parse(item.region_coords) } catch {} }
      detailImg.value = {
        ...item, _id: item.id, image_url: item._imgSrc, original_name: item._label,
        analysis, full_prompt: item.analysis_text || '', parse_result: null,
        genre: item.genre || '', storage_path: item.storage_path || '',
      }
    }
    editingAsset.value = true
  }
  detailVisible.value = true
  loadAvailableTags()
}

function openPendingAnalyze(item) { openCard(item) }

async function deleteAssetItem(item) {
  try { await deleteAsset(item.id); ElMessage.success('已删除'); await loadAll() }
  catch { ElMessage.error('删除失败') }
}
async function deletePendingImage(item) {
  try { await deleteImage(item.id); ElMessage.success('已删除'); await loadAll() }
  catch { ElMessage.error('删除失败') }
}

// ── Tags ──
async function loadAvailableTags() {
  try { const { data } = await listTags(); availableTags.value = data.data }
  catch { availableTags.value = [] }
}
async function handleCreateTag() {
  const name = tagInput.value.trim()
  if (!name) return
  try {
    const { data } = await createTag(name)
    availableTags.value.push(data.data)
    await addTagToImage(data.data.id)
    tagInput.value = ''; showTagInput.value = false
  } catch { ElMessage.error('创建标签失败') }
}
async function addTagToImage(tagId) {
  if (!detailImg.value) return
  const currentIds = (detailImg.value.tags || []).map(t => t.id)
  if (currentIds.includes(tagId)) return
  const newIds = [...currentIds, tagId]
  try {
    const { setImageTags, setAssetTags } = await import('../api/tags')
    const fn = detailImg.value._pending ? setImageTags : setAssetTags
    await fn(detailImg.value._id, newIds)
    detailImg.value.tags = (availableTags.value || []).filter(t => newIds.includes(t.id))
    ElMessage.success('已添加标签')
  } catch { ElMessage.error('添加标签失败') }
}
async function removeTag(tagId) {
  if (!detailImg.value) return
  const { setImageTags, setAssetTags } = await import('../api/tags')
  const fn = detailImg.value._pending ? setImageTags : setAssetTags
  const newIds = (detailImg.value.tags || []).filter(t => t.id !== tagId).map(t => t.id)
  try {
    await fn(detailImg.value._id, newIds)
    detailImg.value.tags = (availableTags.value || []).filter(t => newIds.includes(t.id))
    ElMessage.success('已移除标签')
  } catch { ElMessage.error('移除标签失败') }
}

// ── AI Analysis ──
async function analyzeWithAI() {
  if (!detailImg.value) return
  aiLoading.value = true
  try {
    await analyzeImageWithAI(detailImg.value._id)
    ElMessage.success('AI 解析完成，已自动保存到资产库')
    detailVisible.value = false
    await loadAll()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || 'AI 解析失败')
  }
  aiLoading.value = false
}

// ── Editable analysis groups ──
const tagGroups = [
  { key: 'clothing-style', label: '穿衣风格', icon: '👗',
    cats: [
      { key: 'styles', label: '风格' },
      { key: 'clothing', label: '上装', subkey: 'tops' },
      { key: 'clothing', label: '下装', subkey: 'bottoms' },
      { key: 'clothing', label: '鞋子', subkey: 'shoes' },
      { key: 'clothing', label: '配饰', subkey: 'accessories' },
    ] },
  { key: 'action', label: '人物动作', icon: '🏃',
    cats: [
      { key: 'characters', label: '主体' },
      { key: 'expressions', label: '表情' },
      { key: 'poses', label: '动作' },
    ] },
  { key: 'scene', label: '环境场景', icon: '🏙️',
    cats: [
      { key: 'scenes', label: '场景' },
      { key: 'lighting', label: '光影' },
    ] },
  { key: 'composition', label: '画面构图', icon: '🎬',
    cats: [
      { key: 'composition', label: '角度', subkey: 'angle' },
      { key: 'composition', label: '框景', subkey: 'framing' },
      { key: 'composition', label: '镜头', subkey: 'lens' },
      { key: 'composition', label: '动漫排版', subkey: 'anime_layout' },
      { key: 'composition', label: '文字排版', subkey: 'text_layout' },
    ] },
]

const editStates = reactive({})

function getGroupItems(group, analysis) {
  return group.cats.map(cat => {
    const id = `${group.key}-${cat.key}-${cat.subkey || ''}`
    if (!editStates[id]) editStates[id] = { editing: false, editValue: '' }
    const state = editStates[id]
    let display = ''
    if (cat.subkey) {
      display = analysis?.[cat.key]?.[cat.subkey] || ''
    } else {
      const val = analysis?.[cat.key]
      display = typeof val === 'object' ? Object.values(val).filter(v => v).join(', ') : (val || '')
    }
    return { id, label: cat.label, display, catKey: cat.key, subkey: cat.subkey || null, _state: state }
  })
}

function startEditGroupItem(item) {
  item._state.editing = true
  item._state.editValue = item.display
}
function cancelGroupItem(item) {
  item._state.editing = false
  item._state.editValue = ''
}
async function saveGroupItem(item) {
  if (!detailImg.value?.analysis || !editingAsset.value) return
  const newVal = item._state.editValue.trim()
  item._state.editing = false
  item._state.editValue = ''
  if (item.subkey) {
    if (!detailImg.value.analysis[item.catKey]) detailImg.value.analysis[item.catKey] = {}
    detailImg.value.analysis[item.catKey][item.subkey] = newVal
  } else {
    detailImg.value.analysis[item.catKey] = newVal
  }
  try {
    await updateAssetAnalysis(detailImg.value._id, detailImg.value.analysis)
    ElMessage.success('已更新')
  } catch { ElMessage.error('保存失败') }
}

function hasAnalysis(analysis) {
  if (!analysis || typeof analysis !== 'object') return false
  return piCategories.some(cat => {
    const val = analysis[cat.key]
    if (typeof val === 'object' && val !== null) return Object.values(val).some(v => v && v !== '')
    return val && val !== '' && val !== '未识别'
  })
}

// ── Prompt import ──
const showPromptImport = ref(false)
const promptTab = ref('single')
const piText = ref('')
const piLoading = ref(false)
const piSaving = ref(false)
const piResult = ref(null)
const piSaved = ref(null)
const piBatchText = ref('')
const piBatchLoading = ref(false)
const piBatchResult = ref(null)

const piCategories = [
  { key: 'styles', label: '风格质感', icon: '🎨' }, { key: 'characters', label: '主体人物', icon: '👤' },
  { key: 'expressions', label: '人物表情', icon: '😶' }, { key: 'clothing', label: '穿搭配饰', icon: '👗' },
  { key: 'details', label: '细节质感', icon: '💎' }, { key: 'props', label: '道具物品', icon: '🪭' },
  { key: 'poses', label: '动作姿态', icon: '🏃' }, { key: 'composition', label: '构图空间', icon: '🎬' },
  { key: 'scenes', label: '场景环境', icon: '🏙️' }, { key: 'lighting', label: '光影色调', icon: '☀️' },
]
const piSubLabels = {
  clothing: { tops: '上装', bottoms: '下装', shoes: '鞋子', hosiery: '袜子', bare: '赤脚', accessories: '配饰' },
  details: { skin: '皮肤', tattoo: '纹身', hair: '发丝', body: '身体' },
  composition: { angle: '角度', framing: '框景', lens: '镜头' },
}

async function doAnalyze() {
  if (!piText.value.trim()) { ElMessage.warning('请先粘贴 prompt 文本'); return }
  piLoading.value = true; piSaved.value = null
  try {
    const { data } = await analyzePrompt({ text: piText.value, save: false })
    piResult.value = data.data
    ElMessage.success('AI 分析完成，所有字段已自动识别')
  } catch (e) { ElMessage.error('分析失败：' + (e.response?.data?.detail || e.message)) }
  piLoading.value = false
}
async function doSave() {
  if (!piResult.value) return; piSaving.value = true
  try {
    const { data } = await analyzePrompt({ text: piText.value, save: true })
    piSaved.value = data.data.saved
    ElMessage.success(`已保存模板 + ${data.data.saved.modules_created} 条素材`)
  } catch (e) { ElMessage.error('保存失败：' + (e.response?.data?.detail || e.message)) }
  piSaving.value = false
}
async function doBatchImport() {
  const raw = piBatchText.value.trim()
  if (!raw) { ElMessage.warning('请粘贴要导入的内容'); return }
  let items
  if (raw.startsWith('[') || raw.startsWith('{')) {
    try { const p = JSON.parse(raw); items = Array.isArray(p) ? p : [p] } catch { items = null }
  }
  if (!items) {
    items = raw.split('\n').map(l => l.trim()).filter(l => l.length && !l.startsWith('#') && !l.startsWith('//'))
    items = items.map(l => /^\d+[.、)\s]/.test(l) ? l.replace(/^\d+[.、)\s]/, '').trim() : l)
    items = items.map(text => ({ text }))
  } else { items = items.map(item => typeof item === 'string' ? { text: item } : item) }
  if (!items.length) { ElMessage.warning('没有可导入的内容'); return }
  piBatchLoading.value = true; piBatchResult.value = null
  try {
    const { data } = await batchImport(items)
    piBatchResult.value = data.data
    ElMessage.success(`导入完成：成功 ${data.data.imported} 条，跳过 ${data.data.skipped} 条`)
  } catch (e) { ElMessage.error('批量导入失败：' + (e.response?.data?.detail || e.message)) }
  piBatchLoading.value = false
}

// ── v2.0 helpers ──
const genreLabelMap = {
  anime: '动漫', portrait: '人像', landscape: '风景',
  commercial: '商业设计', illustration: '数字插画', reference: '参考图',
}
function genreLabel(g) { return genreLabelMap[g] || g }

const scenarioFields = computed(() => {
  const sd = detailImg.value?.parse_result?.scenario_detail || {}
  const fields = sd.portrait || sd.manga || sd.commercial || sd.landscape || {}
  const flat = {}
  for (const [k, v] of Object.entries(fields)) {
    if (v && typeof v !== 'object') flat[k] = String(v)
  }
  return flat
})

const genParamFields = computed(() => {
  const gp = detailImg.value?.parse_result?.generation_params || {}
  const flat = {}
  for (const [k, v] of Object.entries(gp)) {
    if (v !== null && v !== undefined && v !== '' && typeof v !== 'object') flat[k] = String(v)
  }
  return flat
})

const metaFields = computed(() => {
  const pr = detailImg.value?.parse_result || {}
  const flat = {}
  const color = pr.color || {}
  for (const [k, v] of Object.entries(color)) {
    if (v && !Array.isArray(v)) flat[`色彩.${k}`] = String(v)
  }
  const lens = pr.lens || {}
  for (const [k, v] of Object.entries(lens)) {
    if (v) flat[`镜头.${k}`] = String(v)
  }
  const quality = pr.quality || {}
  for (const [k, v] of Object.entries(quality)) {
    if (v !== null && v !== undefined && v !== '' && typeof v !== 'object') flat[`品质.${k}`] = String(v)
  }
  return flat
})

onMounted(() => { loadAll(); loadAllTags() })
</script>

<style scoped>
.asset-library { padding: 24px; max-width: 1400px; margin: 0 auto; }
.page-header { display: flex; justify-content: space-between; align-items: flex-end; margin-bottom: 24px; }
.page-title-wrap { display: flex; align-items: baseline; gap: 12px; }
.page-title { font-size: 22px; color: #2c2416; font-weight: 700; font-family: 'ZCOOL XiaoWei', serif; letter-spacing: 2px; }
.page-subtitle { font-size: 13px; color: #b09f84; }

/* Toolbar */
.toolbar { display: flex; align-items: center; gap: 12px; margin-bottom: 20px; flex-wrap: wrap; }
.btn-icon { margin-right: 4px; }
.asset-count { font-size: 12px; color: #b09f84; margin-left: auto; }

/* Asset grid */
.asset-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 16px; }
.asset-card { background: #fefcf7; border: 1px solid #e5dbcd; border-radius: 8px; overflow: hidden; transition: all 0.3s; cursor: pointer; }
.asset-card:hover { border-color: #c9a84c; transform: translateY(-2px); box-shadow: 0 4px 16px rgba(44,36,22,0.1); }
.asset-img-wrap { position: relative; width: 100%; aspect-ratio: 1; background: #f5efe4; overflow: hidden; display: flex; align-items: center; justify-content: center; }
.asset-img-wrap img { width: 100%; height: 100%; object-fit: cover; }
.asset-placeholder { font-size: 48px; opacity: 0.4; }
.asset-info { padding: 10px 12px; }
.asset-name { font-size: 13px; color: #2c2416; font-weight: 500; margin-bottom: 4px; }
.asset-tags { display: flex; flex-wrap: wrap; gap: 3px; margin-bottom: 4px; }
.asset-text { font-size: 11px; color: #b09f84; line-height: 1.4; margin-bottom: 6px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.asset-actions { display: flex; justify-content: space-between; }
.empty-state { text-align: center; padding: 80px 0; color: #b09f84; }

/* ── Upload zone ── */
.upload-zone {
  border: 2px dashed #d9cfc0; border-radius: 12px; padding: 40px 24px; text-align: center;
  cursor: pointer; transition: all 0.3s; background: #fefcf7; margin-bottom: 20px;
}
.upload-zone:hover { border-color: #c9a84c; background: #fcf9f2; }
.upload-zone.drag-over { border-color: #c43a31; background: #fdf0ed; }
.upload-icon { font-size: 40px; margin-bottom: 8px; }
.upload-text { font-size: 15px; color: #2c2416; margin-bottom: 4px; }
.upload-hint { font-size: 12px; color: #b09f84; }
.uploading-hint { text-align: center; color: #b09f84; font-size: 13px; padding: 12px; }

/* ── Gallery grid ── */
.gallery-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 12px; }
.gallery-card { background: #fefcf7; border: 1px solid #e5dbcd; border-radius: 8px; overflow: hidden; }
.gallery-card:hover { border-color: #c9a84c; }
.gallery-img-wrap { position: relative; width: 100%; aspect-ratio: 1; background: #f5efe4; cursor: pointer; overflow: hidden; }
.gallery-img-wrap img { width: 100%; height: 100%; object-fit: cover; }
.gallery-info { padding: 8px 10px; }
.gallery-name { font-size: 12px; color: #2c2416; margin: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.gallery-empty { text-align: center; padding: 40px 0; color: #b09f84; }

.img-status { position: absolute; top: 6px; right: 6px; padding: 2px 8px; border-radius: 3px; font-size: 10px; font-weight: 500; z-index: 2; }
.img-status.done { background: #2c2416; color: #f7f2e9; }
.img-status.pending { background: #c9a84c; color: #fff; }

.img-del-btn { position: absolute; top: 6px; left: 6px; z-index: 3; width: 22px; height: 22px; border-radius: 50%; border: none; background: rgba(0,0,0,0.5); color: #fff; font-size: 11px; cursor: pointer; display: none; align-items: center; justify-content: center; line-height: 1; }
.img-del-btn:hover { background: #c43a31; }
.gallery-card:hover .img-del-btn { display: flex; }

.hover-layer { position: absolute; inset: 0; z-index: 1; background: rgba(44,36,22,0.88); display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 12px; opacity: 0; transition: opacity 0.25s; pointer-events: none; }
.gallery-card:hover .hover-layer { opacity: 1; pointer-events: auto; }
.hover-prompt { font-size: 11px; color: #f0e8d9; line-height: 1.5; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 6; -webkit-box-orient: vertical; word-break: break-all; margin-bottom: 8px; text-align: left; width: 100%; }
.hover-copy { background: #c43a31; color: #fff; border: none; padding: 5px 12px; border-radius: 4px; font-size: 11px; cursor: pointer; }
.hover-copy:hover { background: #a32e26; }

/* ── Image detail ── */
.detail-body { display: flex; gap: 20px; max-height: 70vh; overflow-y: auto; }
.detail-col-left { flex: 0 0 280px; display: flex; flex-direction: column; gap: 12px; }
.detail-img img { width: 100%; border-radius: 6px; border: 1px solid #e5dbcd; }
.detail-analysis { flex: 1; min-width: 0; }
.analysis-section h4 { font-size: 14px; color: #2c2416; margin-bottom: 10px; font-weight: 600; }
.analysis-table { width: 100%; border-collapse: collapse; }
.analysis-table tr { border-bottom: 1px solid #ece4d5; }
.analysis-table td { padding: 6px 4px; font-size: 13px; vertical-align: top; }
.a-key { color: #b09f84; width: 140px; font-weight: 500; white-space: nowrap; }
.a-val { color: #2c2416; word-break: break-all; }
.full-prompt { margin-top: 14px; }
.prompt-box { background: #f5efe4; border: 1px solid #ece4d5; border-radius: 6px; padding: 10px; font-size: 13px; color: #2c2416; line-height: 1.5; word-break: break-all; margin-bottom: 8px; }
.detail-tags { background: #fefcf7; border: 1px solid #e5dbcd; border-radius: 8px; padding: 10px; }
.tags-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.tags-title { font-size: 12px; color: #2c2416; font-weight: 600; }
.tag-input-row { display: flex; gap: 6px; margin-bottom: 8px; }
.tags-list { display: flex; flex-wrap: wrap; gap: 4px; }
.tags-empty { color: #b09f84; font-size: 11px; }
.asset-btn { width: 100%; }
.mode-bar { margin-bottom: 12px; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.mode-label { font-size: 13px; color: #2c2416; font-weight: 500; }
.no-analysis { text-align: center; padding: 40px 20px; color: #b09f84; }
.no-analysis-icon { font-size: 36px; margin-bottom: 8px; }
.analyze-ai-btn { margin-top: 8px; }

/* ── Analysis panels (10-category) ── */
.analysis-panels { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin-bottom: 14px; }
.analysis-panels .panel { border: 1px solid #eee; border-radius: 6px; padding: 8px; background: #fafaf8; }
.analysis-panels .panel.empty { opacity: 0.6; }
.analysis-panels .panel-label { font-size: 11px; font-weight: 600; margin-bottom: 4px; display: flex; align-items: center; gap: 3px; color: #2c2416; }
.analysis-panels .panel-content { font-size: 11px; color: #555; line-height: 1.5; }
.analysis-panels .single-row { display: flex; align-items: flex-start; gap: 4px; }
.analysis-panels .single-val { color: #2c2416; word-break: break-all; flex: 1; }
.analysis-panels .single-val.empty { color: #ccc; }
.analysis-panels .sub-row { display: flex; gap: 3px; padding: 1px 0; align-items: flex-start; }
.analysis-panels .sub-label { color: #999; min-width: 26px; flex-shrink: 0; font-size: 10px; }
.analysis-panels .sub-val { color: #2c2416; word-break: break-all; flex: 1; }
.analysis-panels .sub-row.filled .sub-label { color: #b09f84; }
.sub-copy { background: none; border: none; cursor: pointer; padding: 0 2px; font-size: 11px; opacity: 0.5; flex-shrink: 0; line-height: 1; }
.sub-copy:hover { opacity: 1; }

/* ── Prompt import ── */
.pi-tabs { margin-bottom: 0; }
.input-row { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 12px; }
.input-actions { display: flex; gap: 12px; margin-top: 12px; }
.pi-input-area { margin-bottom: 12px; }
.pi-input-area .field-label { margin-bottom: 8px; }
.field-label { font-size: 13px; font-weight: 600; color: #555; display: block; margin-bottom: 6px; }
.pi-result-card { margin-top: 16px; border: 1px solid #e8e0d4; }
.pi-result-header { display: flex; align-items: center; justify-content: space-between; font-weight: 600; }
.panels { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; }
.panel { border: 1px solid #eee; border-radius: 6px; padding: 10px; background: #fafaf8; }
.panel-label { font-size: 12px; font-weight: 600; margin-bottom: 6px; display: flex; align-items: center; gap: 4px; }
.panel-icon { font-size: 14px; }
.panel-content { font-size: 12px; color: #555; line-height: 1.5; }
.single-val { color: #2c2416; }
.single-val.empty { color: #ccc; }
.sub-row { display: flex; gap: 4px; padding: 2px 0; }
.sub-label { color: #999; min-width: 30px; flex-shrink: 0; font-size: 11px; }
.sub-val { color: #2c2416; }
.sub-row.filled .sub-label { color: #b09f84; }
.full-preview label { font-size: 13px; font-weight: 600; color: #555; display: block; margin-bottom: 4px; }

/* Dialog sizing */
:deep(.import-dialog .el-dialog__body) { padding: 20px 24px; }

/* ── Upload zone inline ── */
.upload-zone-inline {
  border: 2px dashed #d9cfc0; border-radius: 12px; padding: 24px;
  text-align: center; cursor: pointer; transition: all 0.3s;
  background: #fefcf7; margin-bottom: 16px;
}
.upload-zone-inline:hover { border-color: #c9a84c; background: #fcf9f2; }
.upload-zone-inline.drag-over { border-color: #c43a31; background: #fdf0ed; }
.upload-inner { display: flex; align-items: center; justify-content: center; gap: 8px; flex-wrap: wrap; }
.upload-inner-icon { font-size: 24px; }
.upload-inner-text { font-size: 14px; color: #2c2416; }
.upload-inner-hint { font-size: 11px; color: #b09f84; width: 100%; }

/* ── Pending card treatment ── */
.asset-card.pending {
  border-color: rgba(201, 168, 76, 0.25);
}
.asset-card.pending:hover {
  border-color: rgba(201, 168, 76, 0.5);
  transform: translateY(-3px);
  box-shadow: 0 8px 28px rgba(44, 36, 22, 0.13);
}

.asset-card.pending .asset-img-wrap {
  background: #d9d0c2;
}
.asset-card.pending .asset-img-wrap img {
  filter: grayscale(0.7) brightness(0.72);
  transition: filter 0.5s cubic-bezier(0.25, 0.46, 0.45, 0.94);
}
.asset-card.pending:hover .asset-img-wrap img {
  filter: grayscale(0.35) brightness(0.85);
}

/* ── Pending badge (glass pill, top-right) ── */
.pending-badge {
  position: absolute;
  top: 10px;
  right: 10px;
  z-index: 3;
  padding: 4px 14px;
  border-radius: 20px;
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.8px;
  color: rgba(255, 255, 255, 0.95);
  background: linear-gradient(135deg, rgba(196, 58, 49, 0.7), rgba(201, 168, 76, 0.55));
  backdrop-filter: blur(6px);
  -webkit-backdrop-filter: blur(6px);
  border: 1px solid rgba(255, 255, 255, 0.18);
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  pointer-events: none;
  user-select: none;
  transition: all 0.35s ease;
}
.asset-card.pending:hover .pending-badge {
  opacity: 0;
  transform: translateX(8px) scale(0.85);
}

/* ── Pending hover overlay ── */
.pending-hover {
  position: absolute;
  inset: 0;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.35s ease;
  background: radial-gradient(ellipse at center, rgba(44, 36, 22, 0.2) 0%, rgba(44, 36, 22, 0.55) 100%);
}
.asset-card.pending:hover .pending-hover { opacity: 1; }

.pending-hover .el-button {
  transition: all 0.35s cubic-bezier(0.34, 1.56, 0.64, 1);
  transform: translateY(12px) scale(0.92);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2);
  border: 1px solid rgba(255, 255, 255, 0.2);
  background: rgba(255, 255, 255, 0.15);
  color: #fff;
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
}
.pending-hover .el-button:hover {
  background: rgba(255, 255, 255, 0.25);
  border-color: rgba(255, 255, 255, 0.35);
}
.asset-card.pending:hover .pending-hover .el-button {
  transform: translateY(0) scale(1);
}
.uploading-badge {
  display: inline-block; background: #409eff; color: #fff;
  font-size: 11px; padding: 2px 10px; border-radius: 4px;
}

/* ── Genre filter tabs ── */
.genre-tabs {
  display: flex; gap: 6px; margin-bottom: 16px; flex-wrap: wrap;
}
.genre-tab {
  display: inline-block; padding: 4px 14px; border-radius: 16px;
  font-size: 12px; color: #8a7e6d; cursor: pointer;
  background: #f5efe4; border: 1px solid transparent;
  transition: all 0.25s ease;
}
.genre-tab:hover { color: #2c2416; background: #ece4d5; }
.genre-tab.active {
  color: #fff; background: #2c2416; border-color: #2c2416;
  font-weight: 500;
}

/* ── Detail genre badge ── */
.detail-img { position: relative; }
.detail-genre-badge {
  position: absolute; top: 8px; left: 8px; z-index: 2;
  padding: 3px 10px; border-radius: 12px;
  font-size: 11px; font-weight: 500; color: #fff;
  background: rgba(44, 36, 22, 0.75);
  backdrop-filter: blur(4px);
  border: 1px solid rgba(255,255,255,0.12);
}
.version-info {
  font-size: 11px; color: #b09f84; padding: 4px 2px;
  text-align: center;
}
.conf-badge {
  display: inline-block; margin-left: 6px; padding: 0 6px;
  background: #f0e8d8; color: #8a7a5a; border-radius: 3px;
  font-size: 10px; line-height: 1.6;
}

/* ── v2.0 scenario detail sections ── */
.v2-sections { margin-top: 16px; }
.scenario-detail { display: flex; flex-direction: column; gap: 4px; padding: 4px 0; }
.sd-row { display: flex; align-items: flex-start; gap: 8px; font-size: 12px; padding: 2px 0; border-bottom: 1px solid #f5efe4; }
.sd-key { color: #b09f84; min-width: 80px; flex-shrink: 0; font-weight: 500; }
.sd-val { color: #2c2416; word-break: break-all; flex: 1; }
.prompt-fields { display: flex; flex-direction: column; gap: 4px; }
.prompt-fields label { color: #b09f84; font-size: 12px; font-weight: 500; }

/* Collapse style overrides */
:deep(.v2-sections .el-collapse-item__header) { font-size: 13px; }
:deep(.v2-sections .el-collapse-item__content) { padding-bottom: 8px; }

/* ── Editable tag groups ── */
.tag-groups { display: flex; flex-direction: column; gap: 12px; }
.tag-group { border: 1px solid #e5dbcd; border-radius: 8px; overflow: hidden; }
.group-header {
  background: #f5efe4; padding: 6px 12px; font-size: 13px;
  font-weight: 600; color: #2c2416; border-bottom: 1px solid #e5dbcd;
}
.group-items { padding: 6px 12px 8px; display: flex; flex-direction: column; gap: 4px; }
.group-item { display: flex; align-items: flex-start; gap: 6px; font-size: 12px; }
.item-label { color: #b09f84; min-width: 40px; flex-shrink: 0; padding-top: 2px; }
.item-value-wrap { flex: 1; display: flex; align-items: center; gap: 2px; }
.item-value { color: #2c2416; cursor: pointer; padding: 1px 4px; border-radius: 3px; word-break: break-all; line-height: 1.5; }
.item-value:hover { background: #f5efe4; }
.item-value.empty { color: #ccc; }
.item-edit-input { flex: 1; }
.sub-edit {
  background: none; border: none; cursor: pointer; padding: 0 2px;
  font-size: 11px; opacity: 0.3; flex-shrink: 0; line-height: 1;
}
.sub-edit:hover { opacity: 1; }

/* ── Full prompt bar ── */
.full-prompt-bar {
  margin-top: 16px; padding-top: 12px; border-top: 1px solid #e5dbcd;
  text-align: center;
}
</style>
