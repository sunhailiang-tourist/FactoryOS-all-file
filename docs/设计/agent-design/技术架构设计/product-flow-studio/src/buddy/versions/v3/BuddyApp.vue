<script setup lang="ts">
/**
 * Buddy 第三版占位 — 代码隔离，待后续迭代
 */
const emit = defineEmits<{ close: [] }>()
</script>

<template>
  <div class="ph">
    <div class="card">
      <h2>第三版</h2>
      <p>占位壳。与其它版本代码完全隔离，确认方案后再实现。</p>
      <button type="button" @click="emit('close')">返回图谱</button>
    </div>
  </div>
</template>

<style scoped>
.ph {
  flex: 1;
  min-height: 0;
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
}
.card {
  padding: 28px 32px;
  border-radius: 14px;
  background: #fff;
  border: 1px solid rgba(55, 75, 80, 0.12);
  max-width: 420px;
  text-align: center;
}
h2 {
  margin: 0 0 8px;
  color: #1a2228;
}
p {
  margin: 0 0 16px;
  color: #4a5560;
  font-size: 13px;
  line-height: 1.5;
}
button {
  padding: 8px 14px;
  border-radius: 8px;
  background: #1a2228;
  color: #fff;
  font-size: 13px;
}
</style>
