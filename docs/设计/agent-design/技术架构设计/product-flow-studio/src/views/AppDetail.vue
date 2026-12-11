<script setup lang="ts">
/**
 * 应用详情 — 该应用有哪些功能；点功能看处理什么
 */
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { appById, pillarById } from '../shared/product/atlas'

const route = useRoute()
const pillarId = computed(() => String(route.params.pillarId))
const pillar = computed(() => pillarById(pillarId.value))
const app = computed(() => appById(pillarId.value, String(route.params.appId)))
</script>

<template>
  <div v-if="pillar && app" class="page">
    <div class="crumb">
      <RouterLink to="/">宏观三端</RouterLink>
      <span>/</span>
      <RouterLink :to="`/pillar/${pillar.id}`">{{ pillar.label }}</RouterLink>
      <span>/</span>
      <span>{{ app.title }}</span>
    </div>

    <header>
      <p class="belong">{{ pillar.label }} · 下属应用</p>
      <h2>{{ app.title }}</h2>
      <p class="solves">{{ app.solves }}</p>
      <p class="aud">谁用：{{ app.audience }}</p>
    </header>

    <h3>详细功能 · 点进去看「处理什么」</h3>
    <div class="feats">
      <RouterLink
        v-for="f in app.features"
        :key="f.id"
        class="feat"
        :to="`/pillar/${pillar.id}/app/${app.id}/feature/${f.id}`"
      >
        <h4>{{ f.title }}</h4>
        <p><span>解决</span>{{ f.problem }}</p>
        <p><span>产出</span>{{ f.output }}</p>
        <div class="go">查看功能详情 →</div>
      </RouterLink>
    </div>
  </div>
  <div v-else class="miss"><RouterLink to="/">回宏观</RouterLink></div>
</template>

<style scoped>
.page {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 8px 28px 36px;
  max-width: 960px;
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
  color: rgba(232, 230, 225, 0.32);
}
h2 {
  margin: 0 0 10px;
  font-family: 'Instrument Serif', Georgia, serif;
  font-weight: 400;
  font-size: 34px;
}
.solves {
  margin: 0 0 6px;
  font-size: 16px;
  line-height: 1.55;
  color: rgba(232, 230, 225, 0.7);
}
.aud {
  margin: 0 0 28px;
  font-size: 13px;
  color: rgba(232, 230, 225, 0.35);
}
h3 {
  margin: 0 0 14px;
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: rgba(232, 230, 225, 0.35);
  font-weight: 500;
}
.feats {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 12px;
}
.feat {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 16px;
  border-radius: 14px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: #12151c;
  text-decoration: none;
  color: inherit;
}
.feat:hover { border-color: rgba(212, 180, 131, 0.45); }
h4 { margin: 0; font-size: 16px; }
.feat p {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  color: rgba(232, 230, 225, 0.55);
}
.feat span {
  display: inline-block;
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
  color: rgba(232, 230, 225, 0.3);
  margin-right: 6px;
  min-width: 28px;
}
.go { margin-top: auto; font-size: 12px; color: #d4b483; }
.miss { padding: 40px 28px; }
.miss a { color: #d4b483; }
</style>
