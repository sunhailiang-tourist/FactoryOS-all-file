<script setup lang="ts">
/**
 * 侧栏非助理主场 — 资产列表或功能占位（对齐 WorkBuddy）
 */
import { computed } from 'vue'
import { v2Store as s } from '../mock/store'

const title = computed(() => {
  const k = s.sideNavKey.value
  if (k === 'project') return '项目'
  if (k === 'experts') return '专家·技能·连接器'
  if (k === 'library') return '资料库'
  if (k === 'schedule') return '定时任务'
  return '更多'
})

const isPlaceholder = computed(
  () => s.sideNavKey.value === 'schedule' || s.sideNavKey.value === 'more',
)

const items = computed(() => {
  const k = s.sideNavKey.value
  if (k === 'project') return s.filteredAssets('project')
  if (k === 'library') return s.filteredAssets('knowledge')
  if (k === 'experts') return s.filteredAssets('skill')
  return []
})
</script>

<template>
  <section class="place">
    <header>
      <h2>{{ title }}</h2>
      <p v-if="isPlaceholder" class="meta">占位 · 对齐 WorkBuddy 信息架构，本版不展开实现</p>
      <p v-else class="meta">工作资产 · Mock 列表</p>
    </header>
    <ul v-if="!isPlaceholder && items.length">
      <li v-for="a in items" :key="a.id">{{ a.title }}</li>
    </ul>
    <p v-else-if="!isPlaceholder" class="empty">暂无条目</p>
    <div v-else class="card">
      <p>此入口用于市场驯化后的结构对齐，后续再接真实能力。</p>
      <button type="button" @click="s.setSideNav('assistant')">回到助理</button>
    </div>
  </section>
</template>

<style scoped>
.place {
  flex: 1;
  min-width: 0;
  min-height: 0;
  padding: 20px 24px;
  background: #f7f9f8;
  overflow: auto;
}

header h2 {
  margin: 0;
  font-size: 16px;
  color: #1a2228;
}

.meta {
  margin: 6px 0 0;
  font-size: 12px;
  color: #5a6670;
}

ul {
  margin: 18px 0 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

li {
  padding: 12px 14px;
  border-radius: 10px;
  background: #fff;
  border: 1px solid rgba(55, 75, 80, 0.1);
  font-size: 13px;
  color: #2f3d48;
}

.empty {
  margin-top: 24px;
  color: #7a868f;
  font-size: 13px;
}

.card {
  margin-top: 20px;
  max-width: 420px;
  padding: 16px 18px;
  border-radius: 12px;
  background: #fff;
  border: 1px solid rgba(55, 75, 80, 0.1);
}

.card p {
  margin: 0 0 12px;
  font-size: 13px;
  color: #2f3d48;
  line-height: 1.5;
}

.card button {
  padding: 8px 12px;
  border-radius: 8px;
  background: #1a2228;
  color: #fff;
  font-size: 12.5px;
  font-weight: 600;
}
</style>
