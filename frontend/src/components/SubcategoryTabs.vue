<template>
  <div class="st">
    <el-radio-group v-model="val" size="small">
      <el-radio-button label="">全部</el-radio-button>
      <el-radio-button v-for="s in subs" :key="s" :label="s">{{ s }}</el-radio-button>
    </el-radio-group>
  </div>
</template>
<script setup>
import { computed } from 'vue'
const $p = defineProps({ category: String, modelValue: String })
const $e = defineEmits(['update:modelValue'])
const val = computed({ get: () => $p.modelValue, set: v => $e('update:modelValue', v) })
const subs = computed(() => {
  const m = { clothing: ['tops','bottoms','shoes','hosiery','bare','accessories'], details: ['skin','tattoo','hair','body'], composition: ['angle','framing','lens'] }
  return m[$p.category] || []
})
</script>
<style scoped>
.st { margin-bottom: 12px; margin-top: -8px; padding-left: 4px; }
</style>
