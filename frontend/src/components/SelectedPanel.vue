<template>
  <div class="sel-panel">
    <div class="sp-header">
      <span class="sp-title">已选标签</span>
      <span class="sp-count">{{ tags.length }} 项</span>
    </div>
    <div v-if="!tags.length" class="empty">左侧点选标签，组合生成 Prompt</div>
    <div v-else class="sp-tags">
      <el-tag v-for="(t,i) in tags" :key="i" closable @close="remove(i)" class="sp-tag">{{ t.name }}</el-tag>
    </div>
  </div>
</template>
<script setup>
const $p = defineProps({ tags: Array })
const $e = defineEmits(['update:tags'])
function remove(i) { const list = [...$p.tags]; list.splice(i,1); $e('update:tags',list) }
</script>
<style scoped>
.sel-panel { background: #f5efe4; border-radius: 6px; padding: 12px; min-height: 56px; }
.sp-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.sp-title { font-size: 13px; font-weight: 600; color: #2c2416; }
.sp-count { font-size: 11px; color: #b09f84; }
.empty { color: #c9b99e; font-size: 12px; text-align: center; padding: 12px 16px; }
.sp-tags { display: flex; flex-wrap: wrap; gap: 4px; }
.sp-tag { background: #ece4d5 !important; color: #2c2416 !important; border: none !important; border-radius: 3px; }
.sp-tag .el-tag__close { color: #6b5d4d; }
.sp-tag .el-tag__close:hover { color: #c43a31; background: transparent; }
</style>
