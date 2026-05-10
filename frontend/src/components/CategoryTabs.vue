<template>
  <div class="ct">
    <el-radio-group v-model="val" size="small">
      <el-radio-button label="">全部</el-radio-button>
      <el-radio-button label="styles">风格</el-radio-button>
      <el-radio-button label="characters">人物</el-radio-button>
      <el-radio-button label="expressions">表情</el-radio-button>
      <el-radio-button label="clothing">穿搭</el-radio-button>
      <el-radio-button label="details">细节</el-radio-button>
      <el-radio-button label="props">道具</el-radio-button>
      <el-radio-button label="poses">姿势</el-radio-button>
      <el-radio-button label="composition">构图</el-radio-button>
      <el-radio-button label="scenes">场景</el-radio-button>
      <el-radio-button label="lighting">光影</el-radio-button>
    </el-radio-group>
  </div>
</template>
<script setup>
const $e = defineEmits(['update:modelValue'])
const $p = defineProps({ modelValue: String })
const val = computed({ get: () => $p.modelValue, set: v => $e('update:modelValue', v) })
import { computed } from 'vue'
</script>
<style scoped>
.ct { margin-bottom: 16px; padding: 4px 0; }
</style>
