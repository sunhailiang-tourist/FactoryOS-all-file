<script setup lang="ts">
/**
 * 端详情 — 这一端解决什么 · 下属有哪些应用（再点进应用看功能）
 */
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { pillarById } from '../shared/product/atlas'

const route = useRoute()
const pillar = computed(() => pillarById(String(route.params.pillarId)))
</script>

<template>
  <div v-if="pillar" class="page">
    <div class="crumb">
      <RouterLink to="/">宏观三端</RouterLink>
      <span>/</span>
      <span>{{ pillar.label }}</span>
    </div>

    <header class="head" :class="pillar.id">
      <div class="ord">{{ pillar.ord }}</div>
      <div>
        <h2>{{ pillar.label }}</h2>
        <p class="mission">{{ pillar.mission }}</p>
      </div>
    </header>

    <div class="facts">
      <article>
        <h3>解决什么问题</h3>
        <p>{{ pillar.solves }}</p>
      </article>
      <article>
        <h3>没有它会怎样</h3>
        <p>{{ pillar.ifMissing }}</p>
      </article>
      <article>
        <h3>交出什么</h3>
        <ul>
          <li v-for="d in pillar.delivers" :key="d">{{ d }}</li>
        </ul>
      </article>
    </div>

    <section>
      <h3 class="sec">本端下属应用 / 模块 · 点进去看详细功能</h3>
      <div class="apps">
        <RouterLink
          v-for="a in pillar.apps"
          :key="a.id"
          class="app"
          :to="`/pillar/${pillar.id}/app/${a.id}`"
        >
          <h4>{{ a.title }}</h4>
          <p class="solves">{{ a.solves }}</p>
          <p class="aud">谁用：{{ a.audience }}</p>
          <p class="n">{{ a.features.length }} 项功能 →</p>
        </RouterLink>
      </div>
    </section>
  </div>
  <div v-else class="miss"><RouterLink to="/">回宏观</RouterLink></div>
</template>

<style scoped>
.page {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 8px 28px 36px;
}
.crumb {
  display: flex;
  gap: 8px;
  font-size: 12px;
  color: rgba(232, 230, 225, 0.32);
  margin-bottom: 18px;
}
.crumb a { color: #d4b483; text-decoration: none; }
.head {
  display: flex;
  gap: 16px;
  align-items: flex-start;
  margin-bottom: 22px;
  padding-bottom: 18px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}
.head.agent .ord { color: #a78bfa; }
.head.server .ord { color: #5b8def; }
.head.client .ord { color: #3dba9c; }
.ord {
  font-family: 'JetBrains Mono', monospace;
  font-size: 28px;
  line-height: 1;
}
h2 {
  margin: 0 0 8px;
  font-family: 'Instrument Serif', Georgia, serif;
  font-weight: 400;
  font-size: 36px;
}
.mission {
  margin: 0;
  font-size: 16px;
  line-height: 1.55;
  color: rgba(232, 230, 225, 0.6);
  max-width: 720px;
}
.facts {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 28px;
}
@media (max-width: 900px) {
  .facts { grid-template-columns: 1fr; }
}
article {
  padding: 16px;
  border-radius: 12px;
  background: #12151c;
  border: 1px solid rgba(255, 255, 255, 0.06);
}
article h3, .sec {
  margin: 0 0 10px;
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: rgba(232, 230, 225, 0.35);
  font-weight: 500;
}
article p, article li {
  margin: 0;
  font-size: 14px;
  line-height: 1.6;
  color: rgba(232, 230, 225, 0.7);
}
article ul { margin: 0; padding-left: 16px; }
.sec { margin-bottom: 14px; }
.apps {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 12px;
}
.app {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 18px 16px;
  border-radius: 14px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: #0e1118;
  text-decoration: none;
  color: inherit;
}
.app:hover { border-color: rgba(212, 180, 131, 0.45); }
h4 { margin: 0; font-size: 17px; }
.solves {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  color: rgba(232, 230, 225, 0.6);
  flex: 1;
}
.aud {
  margin: 0;
  font-size: 12px;
  color: rgba(232, 230, 225, 0.35);
}
.n { margin: 0; font-size: 13px; color: #d4b483; }
.miss { padding: 40px 28px; }
.miss a { color: #d4b483; }
</style>
