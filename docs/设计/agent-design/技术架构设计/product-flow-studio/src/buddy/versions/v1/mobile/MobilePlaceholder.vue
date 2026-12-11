<script setup lang="ts">
/**
 * 手机占位页 — 专家 / 资料库 / 项目（对齐 PC SideNav 能力，轻量演示）
 */
import { computed } from 'vue'
import { v1Store as s } from '../mock/store'
import type { MobileTab } from '../mock/types'

const props = defineProps<{ tab: Extract<MobileTab, 'experts' | 'library' | 'project'> }>()

const meta = computed(() => {
  if (props.tab === 'experts') {
    return {
      title: '专家 · 技能 · 连接器',
      hint: '对齐 PC「专家·技能·连接器」。岗位策略与连接器在此选用（Mock）。',
      kind: 'skill' as const,
    }
  }
  if (props.tab === 'library') {
    return {
      title: '资料库',
      hint: '对齐 PC「资料库」。SOP、质检卡、OCR 说明等（Mock）。',
      kind: 'knowledge' as const,
    }
  }
  return {
    title: '项目',
    hint: '对齐 PC「项目」。今日闭环与产线协同试点（Mock）。',
    kind: 'project' as const,
  }
})

const rows = computed(() => s.filteredAssets(meta.value.kind))
</script>

<template>
  <section class="m-ph">
    <header class="hd">
      <h1>{{ meta.title }}</h1>
      <p>{{ meta.hint }}</p>
    </header>
    <ul class="list">
      <li v-for="a in rows" :key="a.id">{{ a.title }}</li>
      <li v-if="!rows.length" class="empty">暂无条目</li>
    </ul>
  </section>
</template>

<style scoped>
.m-ph {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  background: #f2f2f7;
  padding: 8px 0 20px;
  color: #000;
}

.hd {
  margin: 8px 16px 12px;
  padding: 14px 16px;
  background: #fff;
  border-radius: 12px;
}

.hd h1 {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.3px;
}

.hd p {
  margin: 6px 0 0;
  font-size: 13px;
  line-height: 18px;
  color: rgba(60, 60, 67, 0.6);
}

.list {
  list-style: none;
  margin: 0 16px;
  padding: 0;
  background: #fff;
  border-radius: 12px;
  overflow: hidden;
}

.list li {
  padding: 14px 16px;
  font-size: 17px;
  border-bottom: 0.5px solid rgba(60, 60, 67, 0.12);
}

.list li:last-child {
  border-bottom: none;
}

.empty {
  color: rgba(60, 60, 67, 0.45);
}
</style>
