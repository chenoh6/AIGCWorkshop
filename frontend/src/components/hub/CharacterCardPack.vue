<template>
  <div class="card-pack" :class="{ flipped: showBack }" @click="showBack = !showBack">
    <div class="pack-inner">
      <!-- Front: image + name -->
      <div class="pack-face pack-front">
        <div class="pack-img-wrap">
          <img v-if="card.image_url" :src="card.image_url" :alt="card.name" />
          <div v-else class="pack-img-placeholder">🎴</div>
        </div>
        <div class="pack-label">{{ card.name }}</div>
        <div class="pack-badge">人物卡</div>
        <div class="pack-corner-seal">{{ card.tags?.[0] || '角色' }}</div>
      </div>
      <!-- Back: features + gen prompt -->
      <div class="pack-face pack-back">
        <div class="pack-back-scroll">
          <div class="pb-section">
            <div class="pb-label">人设特征</div>
            <p class="pb-text">{{ card.features_text || '暂无' }}</p>
          </div>
          <div class="pb-section">
            <div class="pb-label">生图提示词</div>
            <p class="pb-text pb-prompt">{{ card.gen_prompt || '暂无' }}</p>
          </div>
          <div v-if="card.tags?.length" class="pb-tags">
            <el-tag v-for="t in card.tags" :key="t" size="small">{{ t }}</el-tag>
          </div>
        </div>
        <div class="pack-hint">点击翻转</div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref } from 'vue'
defineProps({ card: { type: Object, required: true } })
const showBack = ref(false)
</script>
<style scoped>
.card-pack {
  width: 220px; height: 340px; perspective: 1000px; cursor: pointer;
  flex-shrink: 0;
}
.pack-inner {
  position: relative; width: 100%; height: 100%; transition: transform 0.6s;
  transform-style: preserve-3d;
}
.card-pack.flipped .pack-inner { transform: rotateY(180deg); }
.pack-face {
  position: absolute; width: 100%; height: 100%; backface-visibility: hidden;
  border-radius: 10px; overflow: hidden;
  background: linear-gradient(145deg, #fefcf7, #f5efe4);
  border: 2px solid #e5dbcd; box-shadow: 2px 4px 12px rgba(44,36,22,0.12);
}
.pack-front .pack-img-wrap {
  height: 220px; overflow: hidden; background: #f5efe4;
  display: flex; align-items: center; justify-content: center;
}
.pack-front .pack-img-wrap img { width: 100%; height: 100%; object-fit: cover; }
.pack-img-placeholder { font-size: 48px; }
.pack-label {
  padding: 10px 12px 4px; font-size: 14px; font-weight: 600;
  color: #2c2416; font-family: 'ZCOOL XiaoWei', serif; letter-spacing: 1px;
}
.pack-badge {
  position: absolute; top: 8px; right: 8px;
  background: #c43a31; color: #f7f2e9; font-size: 10px;
  padding: 2px 8px; border-radius: 3px; letter-spacing: 1px;
}
.pack-corner-seal {
  position: absolute; bottom: 8px; right: 10px;
  font-family: 'ZCOOL XiaoWei', serif; font-size: 10px;
  color: rgba(201,168,76,0.3); transform: rotate(-5deg); letter-spacing: 1px;
}
.pack-back {
  transform: rotateY(180deg); padding: 14px;
  display: flex; flex-direction: column;
}
.pack-back-scroll { flex: 1; overflow-y: auto; }
.pb-section { margin-bottom: 10px; }
.pb-label {
  font-size: 11px; color: #c43a31; font-weight: 600;
  letter-spacing: 1px; margin-bottom: 4px;
  font-family: 'ZCOOL XiaoWei', serif;
}
.pb-text { font-size: 12px; color: #6b5d4d; line-height: 1.6; margin: 0; }
.pb-prompt { font-size: 11px; color: #2c2416; background: #f7f2e9; padding: 6px; border-radius: 4px; }
.pb-tags { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 8px; }
.pack-hint {
  text-align: center; font-size: 10px; color: #b09f84; margin-top: 6px;
  letter-spacing: 1px;
}
</style>
