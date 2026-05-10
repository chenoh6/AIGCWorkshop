<template>
  <div class="tagcloud-wrap">
    <div class="tc-header">
      <span class="tc-count">{{ filtered.length }} 标签</span>
    </div>
    <div class="cloud">
      <el-check-tag v-for="t in filtered" :key="t.name" :checked="isChecked(t)" @change="toggle(t)" size="small" style="margin:3px">
        {{ t.name }}
      </el-check-tag>
    </div>
  </div>
</template>
<script setup>
import { computed } from 'vue'
const $p = defineProps({ tags: Array, selected: Array, category: { type: String, default: '' } })
const $e = defineEmits(['update:selected'])
const filtered = computed(() =>
  $p.tags.filter(t => !$p.category || t.contexts.some(c => c.category === $p.category))
)
function isChecked(t) {
  return $p.selected?.some(s => s.name === t.name && s.category === t.contexts[0].category)
}
function toggle(tag) {
  let list = [...($p.selected || [])]
  const ctx = tag.contexts[0]
  const idx = list.findIndex(s => s.name === tag.name && s.category === ctx.category)
  if (idx >= 0) list.splice(idx, 1)
  else list.push({ name: tag.name, category: ctx.category, subcategory: ctx.subcategory || null })
  $e('update:selected', list)
}
</script>
<style scoped>
.tagcloud-wrap { background: transparent; }
.tc-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.tc-count { font-size: 12px; color: #b09f84; }
.cloud { max-height: 280px; overflow-y: auto; padding: 4px 0; }
.cloud::-webkit-scrollbar { width: 4px; }
.cloud::-webkit-scrollbar-thumb { background: #e5dbcd; border-radius: 2px; }
</style>
