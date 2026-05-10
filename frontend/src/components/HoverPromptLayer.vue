<template>
  <div class="hover" v-if="visible">
    <div class="panels">
      <el-tag v-for="(m,i) in modules" :key="i" size="small" type="danger" effect="dark" style="margin:2px">{{ m.category }}{{ m.subcategory ? '/'+m.subcategory : '' }}</el-tag>
    </div>
    <p class="txt">{{ prompt?.slice(0,200) }}...</p>
  </div>
</template>
<script setup>
defineProps({ modules: Array, prompt: String, visible: { type: Boolean, default: true } })
</script>
<style scoped>
.hover { position: absolute; bottom: 100%; left: 0; right: 0; background: rgba(0,0,0,.9); padding: 12px; border-radius: 8px 8px 0 0; z-index: 10; }
.panels { margin-bottom: 8px; }
.txt { color: #ccc; font-size: 12px; }
</style>
