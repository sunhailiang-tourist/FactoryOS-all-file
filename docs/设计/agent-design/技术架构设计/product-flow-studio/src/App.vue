<script setup lang="ts">
/**
 * 壳 — 宏观图谱为主；Buddy 仅由画布「Ax Buddy PC」双击进入
 */
import { computed } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'

const route = useRoute()
const isBuddy = computed(() => route.name === 'buddy')
</script>

<template>
  <div class="app" :class="{ 'app--buddy': isBuddy }">
    <header v-if="!isBuddy">
      <div class="brand">
        <div class="kicker">FactoryOS</div>
        <h1>Ax Buddy <em>体系关系图谱</em></h1>
      </div>
      <nav class="tabs">
        <RouterLink class="tab" :class="{ on: route.name === 'overview' }" to="/">
          宏观图谱
        </RouterLink>
        <RouterLink class="tab" :class="{ on: route.params.pillarId === 'server' }" to="/pillar/server">
          服务端
        </RouterLink>
        <RouterLink class="tab" :class="{ on: route.params.pillarId === 'agent' }" to="/pillar/agent">
          Agent
        </RouterLink>
        <RouterLink class="tab" :class="{ on: route.params.pillarId === 'client' }" to="/pillar/client">
          桌面 / App
        </RouterLink>
      </nav>
    </header>
    <RouterView class="view" />
  </div>
</template>

<style scoped>
.app {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #0b0d12;
}
.app--buddy {
  background: #d4ddd9;
}
.view {
  flex: 1;
  min-height: 0;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
header {
  flex: none;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  padding: 16px 20px 10px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  flex-wrap: wrap;
}
.kicker {
  font-size: 10px;
  letter-spacing: 0.24em;
  text-transform: uppercase;
  color: rgba(232, 230, 225, 0.32);
  margin-bottom: 4px;
}
h1 {
  margin: 0;
  font-family: 'Instrument Serif', Georgia, serif;
  font-weight: 400;
  font-size: 22px;
}
h1 em {
  font-style: italic;
  color: rgba(232, 230, 225, 0.5);
}
.tabs { display: flex; gap: 4px; flex-wrap: wrap; }
.tab {
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 12px;
  color: rgba(232, 230, 225, 0.5);
  text-decoration: none;
  border: 1px solid transparent;
}
.tab.on {
  color: #e8e6e1;
  background: #171b24;
  border-color: rgba(255, 255, 255, 0.14);
}
</style>
