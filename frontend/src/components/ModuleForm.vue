<template>
  <el-dialog :model-value="visible" @update:model-value="$emit('update:visible',$event)" :title="module ? '编辑素材' : '新增素材'" width="520px" class="ink-dialog">
    <el-form :model="form" label-width="80px">
      <el-form-item label="名称"><el-input v-model="form.name" placeholder="素材名称" /></el-form-item>
      <el-form-item label="分类">
        <el-select v-model="form.category" placeholder="选择分类">
          <el-option v-for="c in cats" :key="c.value" :label="c.label" :value="c.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="子分类" v-if="showSub">
        <el-select v-model="form.subcategory" placeholder="选择子分类">
          <el-option label="无" value="" />
          <el-option v-for="s in subs" :key="s" :label="s" :value="s" />
        </el-select>
      </el-form-item>
      <el-form-item label="内容"><el-input v-model="form.content" type="textarea" :rows="4" placeholder="输入 prompt 内容" /></el-form-item>
      <el-form-item label="标签"><el-input v-model="tagStr" placeholder="逗号分隔多个标签" /></el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="$emit('update:visible',false)">取消</el-button>
      <el-button type="primary" @click="submit">保存</el-button>
    </template>
  </el-dialog>
</template>
<script setup>
import { ref, computed, watch } from 'vue'
import { createModule, updateModule } from '../api/modules'
import { ElMessage } from 'element-plus'

const cats = [
  {label:'风格',value:'styles'},{label:'人物',value:'characters'},{label:'表情',value:'expressions'},
  {label:'穿搭',value:'clothing'},{label:'细节',value:'details'},{label:'道具',value:'props'},
  {label:'姿势',value:'poses'},{label:'构图',value:'composition'},{label:'场景',value:'scenes'},{label:'光影',value:'lighting'},
]
const subMap = { clothing: ['tops','bottoms','shoes','hosiery','bare','accessories'], details: ['skin','tattoo','hair','body'], composition: ['angle','framing','lens'] }

const $p = defineProps({ visible: Boolean, module: Object })
const $e = defineEmits(['update:visible','saved'])
const form = ref({ name:'',category:'',subcategory:'',content:'',tags:[] })
const tagStr = ref('')

const subs = computed(() => subMap[form.value.category] || [])
const showSub = computed(() => subMap[form.value.category] !== undefined)

watch(() => $p.module, (m) => {
  if (m) { form.value = { name:m.name,category:m.category,subcategory:m.subcategory||'',content:m.content,tags:m.tags||[]}; tagStr.value = (m.tags||[]).join(',') }
  else { form.value = { name:'',category:'',subcategory:'',content:'',tags:[] }; tagStr.value = '' }
}, { immediate: true })

async function submit() {
  form.value.tags = tagStr.value.split(',').map(s=>s.trim()).filter(Boolean)
  $p.module ? await updateModule($p.module.id, form.value) : await createModule(form.value)
  ElMessage.success('已保存')
  $e('update:visible', false)
  $e('saved')
}
</script>
