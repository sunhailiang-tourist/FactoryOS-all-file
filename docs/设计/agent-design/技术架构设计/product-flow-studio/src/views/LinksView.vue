<script setup lang="ts">
/**
 * 体系衔接 — 结构边说明
 */
import { RouterLink } from 'vue-router'
import { STRUCTURE_EDGES } from '../shared/product/atlas'
</script>

<template>
  <div class="page">
    <div class="crumb">
      <RouterLink to="/">宏观配置</RouterLink>
      <span>/</span>
      <span>体系衔接</span>
    </div>
    <h2>服务端 · Agent · 桌面/App 如何接成一套</h2>
    <p class="lead">
      工厂产物进服务端货架 → Catalog 到桌面/App → 桌面走厂务三角色 → 确认进内核；
      App 只跟进度/结果，禁止发重任务。
    </p>
    <div class="list">
      <div
        v-for="e in STRUCTURE_EDGES"
        :key="e.id"
        class="row"
        :class="{ bad: e.forbidden }"
      >
        <span class="id">{{ e.id }}</span>
        <span>{{ e.from }} → {{ e.to }}</span>
        <strong>{{ e.label }}</strong>
      </div>
    </div>
  </div>
</template>

<style scoped>
.page {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 8px 28px 36px;
  max-width: 800px;
}
.crumb {
  display: flex;
  gap: 8px;
  font-size: 12px;
  color: rgba(232, 230, 225, 0.32);
  margin-bottom: 16px;
}
.crumb a { color: #d4b483; text-decoration: none; }
h2 {
  margin: 0 0 10px;
  font-family: 'Instrument Serif', Georgia, serif;
  font-weight: 400;
  font-size: 30px;
}
.lead {
  margin: 0 0 22px;
  font-size: 14px;
  line-height: 1.6;
  color: rgba(232, 230, 225, 0.5);
}
.list { display: flex; flex-direction: column; gap: 8px; }
.row {
  display: grid;
  grid-template-columns: 48px 1.2fr 1.4fr;
  gap: 10px;
  padding: 12px 14px;
  border-radius: 10px;
  background: #12151c;
  border: 1px solid rgba(255, 255, 255, 0.06);
  font-size: 13px;
  color: rgba(232, 230, 225, 0.7);
}
.row.bad { color: #e07a5f; }
.id {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  color: rgba(232, 230, 225, 0.35);
}
strong { font-weight: 500; color: rgba(232, 230, 225, 0.85); }
.row.bad strong { color: #e07a5f; }
</style>
