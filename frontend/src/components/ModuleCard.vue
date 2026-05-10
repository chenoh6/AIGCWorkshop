<template>
  <el-card class="mc" shadow="hover" :class="{ selected }" @click="onSelect">
    <div class="head">
      <el-tag size="small" class="cat-tag">{{ module.category }}{{ module.subcategory ? '/'+module.subcategory : '' }}</el-tag>
      <div class="btns" @click.stop>
        <el-button size="small" text @click.stop="doCopy">
          <span class="btn-icon">📋</span> 复制
        </el-button>
        <el-button size="small" text @click.stop="$emit('edit',module)">编辑</el-button>
        <el-popconfirm title="确认删除?" confirm-button-text="确定" cancel-button-text="取消" @confirm="$emit('delete',module.id)">
          <template #reference><el-button size="small" text class="del-btn" @click.stop>删除</el-button></template>
        </el-popconfirm>
      </div>
    </div>
    <p class="content">{{ module.content }}</p>
    <div class="tags">
      <el-tag v-for="t in module.tags" :key="t" size="small" class="mod-tag">{{ t }}</el-tag>
    </div>
  </el-card>
</template>
<script setup>
import { ElMessage } from 'element-plus'
const $p = defineProps({ module: Object, selected: { type: Boolean, default: false } })
const $e = defineEmits(['select', 'edit', 'delete'])
function onSelect() { $e('select', $p.module) }
async function doCopy() {
  try { await navigator.clipboard.writeText($p.module.content); ElMessage.success('已复制') }
  catch { /* fallback */ }
}
</script>
<style scoped>
.mc { cursor: pointer; border: none !important; border-radius: 8px; background: linear-gradient(135deg, #fefcf7 0%, #f7f2e9 100%) !important; box-shadow: 0 1px 4px rgba(44,36,22,0.08) !important; transition: all 0.3s ease; }
.mc:hover { transform: translateY(-2px); box-shadow: 0 4px 16px rgba(44,36,22,0.12) !important; }
.mc.selected { background: linear-gradient(135deg, #f7f2e9 0%, #ece4d5 100%) !important; box-shadow: 0 0 0 2px #c9a84c, 0 4px 16px rgba(44,36,22,0.12) !important; }
.head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.btns { display: flex; gap: 2px; }
.btns .el-button { color: #6b5d4d; font-size: 12px; }
.btns .el-button:hover { color: #c43a31; }
.del-btn:hover { color: #c43a31 !important; }
.btn-icon { margin-right: 2px; }
.cat-tag { background: #2c2416 !important; color: #f7f2e9 !important; border: none !important; border-radius: 3px; font-size: 11px; letter-spacing: 0.5px; }
.mc.selected .cat-tag { background: #c9a84c !important; color: #2c2416 !important; }
.content { font-size: 13px; color: #2c2416; line-height: 1.6; padding: 8px 0; }
.tags { margin-top: 6px; }
.mod-tag { background: #ece4d5 !important; color: #6b5d4d !important; border: none !important; border-radius: 3px; margin: 2px; font-size: 11px; }
</style>
