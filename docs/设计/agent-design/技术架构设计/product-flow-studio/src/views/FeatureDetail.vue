<script setup lang="ts">
/**
 * 功能详情 — 解决什么 / 处理什么 / 怎么做 / 产出形态 / 不做
 */
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { appById, featureById, pillarById } from '../shared/product/atlas'

const route = useRoute()
const pillarId = computed(() => String(route.params.pillarId))
const appId = computed(() => String(route.params.appId))
const pillar = computed(() => pillarById(pillarId.value))
const app = computed(() => appById(pillarId.value, appId.value))
const feature = computed(() =>
  featureById(pillarId.value, appId.value, String(route.params.featureId)),
)
</script>

<template>
  <div v-if="pillar && app && feature" class="page">
    <div class="crumb">
      <RouterLink to="/">宏观三端</RouterLink>
      <span>/</span>
      <RouterLink :to="`/pillar/${pillar.id}`">{{ pillar.label }}</RouterLink>
      <span>/</span>
      <RouterLink :to="`/pillar/${pillar.id}/app/${app.id}`">{{ app.title }}</RouterLink>
      <span>/</span>
      <span>{{ feature.title }}</span>
    </div>

    <p class="belong">功能说明（不是节点属性）</p>
    <h2>{{ feature.title }}</h2>

    <div class="grid">
      <article>
        <h3>解决什么问题</h3>
        <p>{{ feature.problem }}</p>
      </article>
      <article>
        <h3>具体处理什么</h3>
        <p>{{ feature.handles }}</p>
      </article>
      <article>
        <h3>怎么做</h3>
        <p>{{ feature.how }}</p>
      </article>
      <article class="ok">
        <h3>产出 · 形态</h3>
        <p>{{ feature.output }}</p>
      </article>
      <article class="bad wide">
        <h3>明确不做</h3>
        <p>{{ feature.notDoes }}</p>
      </article>
    </div>

    <RouterLink class="back" :to="`/pillar/${pillar.id}/app/${app.id}`">
      ← 返回「{{ app.title }}」全部功能
    </RouterLink>
  </div>
  <div v-else class="miss"><RouterLink to="/">回宏观</RouterLink></div>
</template>

<style scoped>
.page {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 8px 28px 36px;
  max-width: 860px;
}
.crumb {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 12px;
  color: rgba(232, 230, 225, 0.32);
  margin-bottom: 18px;
}
.crumb a { color: #d4b483; text-decoration: none; }
.belong {
  margin: 0 0 8px;
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #d4b483;
}
h2 {
  margin: 0 0 24px;
  font-family: 'Instrument Serif', Georgia, serif;
  font-weight: 400;
  font-size: 36px;
}
.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}
@media (max-width: 700px) {
  .grid { grid-template-columns: 1fr; }
}
article {
  padding: 18px 16px;
  border-radius: 14px;
  background: #12151c;
  border: 1px solid rgba(255, 255, 255, 0.06);
}
article.ok { border-color: rgba(107, 203, 138, 0.3); }
article.bad { border-color: rgba(224, 122, 95, 0.35); }
article.wide { grid-column: 1 / -1; }
h3 {
  margin: 0 0 10px;
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: rgba(232, 230, 225, 0.35);
  font-weight: 500;
}
p {
  margin: 0;
  font-size: 15px;
  line-height: 1.65;
  color: rgba(232, 230, 225, 0.75);
}
.back {
  display: inline-block;
  margin-top: 28px;
  color: #d4b483;
  text-decoration: none;
  font-size: 13px;
}
.miss { padding: 40px 28px; }
.miss a { color: #d4b483; }
</style>
