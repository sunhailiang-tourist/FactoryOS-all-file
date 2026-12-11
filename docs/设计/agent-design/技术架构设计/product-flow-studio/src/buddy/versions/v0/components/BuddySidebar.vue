<script setup lang="ts">
/**
 * 左侧导航 — 模式切换 + 功能区
 */
import { buddyStore } from '../mock/warehouse'
import type { NavPane } from '../mock/types'

const s = buddyStore

const nav: { id: NavPane; label: string; badge?: () => number }[] = [
  { id: 'home', label: '工作台' },
  { id: 'agents', label: '办公 Agent' },
  { id: 'im', label: '消息', badge: () => s.unreadTotal.value },
  { id: 'org', label: '组织' },
  { id: 'roles', label: '角色台' },
  { id: 'admin', label: '企业管理' },
]

function go(id: NavPane) {
  if (s.mode.value === 'personal' && (id === 'org' || id === 'admin' || id === 'roles')) {
    s.pushToast('企业能力需先切换到企业模式')
    return
  }
  s.pane.value = id
}
</script>

<template>
  <aside class="side">
    <div class="mode">
      <button
        type="button"
        :class="{ on: s.mode.value === 'personal' }"
        @click="s.setMode('personal')"
      >
        个人
      </button>
      <button
        type="button"
        :class="{ on: s.mode.value === 'enterprise' }"
        @click="s.setMode('enterprise')"
      >
        企业
      </button>
    </div>

    <div v-if="s.mode.value === 'enterprise'" class="ent-pick">
      <label>当前企业</label>
      <select
        :value="s.enterpriseId.value"
        @change="s.setEnterprise(($event.target as HTMLSelectElement).value)"
      >
        <option v-for="e in s.enterprises" :key="e.id" :value="e.id">
          {{ e.name }}
        </option>
      </select>
    </div>

    <nav class="nav">
      <button
        v-for="item in nav"
        :key="item.id"
        type="button"
        class="nav-item"
        :class="{
          on: s.pane.value === item.id,
          muted: s.mode.value === 'personal' && ['org', 'admin', 'roles'].includes(item.id),
        }"
        @click="go(item.id)"
      >
        <span>{{ item.label }}</span>
        <em v-if="item.badge && item.badge() > 0">{{ item.badge() }}</em>
      </button>
    </nav>

    <p class="hint">纯 Mock · 无真实后端</p>
  </aside>
</template>

<style scoped>
.side {
  width: 200px;
  flex: none;
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 14px 12px;
  border-right: 1px solid rgba(255, 255, 255, 0.07);
  background: rgba(0, 0, 0, 0.22);
}

.mode {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4px;
  padding: 3px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.04);
}

.mode button {
  padding: 7px 0;
  border-radius: 6px;
  font-size: 12px;
  color: rgba(232, 230, 225, 0.45);
}

.mode button.on {
  color: #0b0d12;
  background: #3dba9c;
  font-weight: 600;
}

.ent-pick label {
  display: block;
  font-size: 10px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: rgba(232, 230, 225, 0.35);
  margin-bottom: 4px;
}

.ent-pick select {
  width: 100%;
  padding: 6px 8px;
  border-radius: 6px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: #12151c;
  color: #e8e6e1;
  font-size: 12px;
}

.nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1;
}

.nav-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 9px 10px;
  border-radius: 8px;
  font-size: 13px;
  color: rgba(232, 230, 225, 0.55);
  text-align: left;
}

.nav-item:hover {
  background: rgba(255, 255, 255, 0.04);
  color: #e8e6e1;
}

.nav-item.on {
  background: rgba(61, 186, 156, 0.14);
  color: #e8e6e1;
  border: 1px solid rgba(61, 186, 156, 0.28);
}

.nav-item.muted {
  opacity: 0.4;
}

.nav-item em {
  font-style: normal;
  font-size: 10px;
  min-width: 16px;
  padding: 1px 5px;
  border-radius: 99px;
  background: #e07a5f;
  color: #0b0d12;
  text-align: center;
}

.hint {
  margin: 0;
  font-size: 10px;
  color: rgba(232, 230, 225, 0.28);
}
</style>
