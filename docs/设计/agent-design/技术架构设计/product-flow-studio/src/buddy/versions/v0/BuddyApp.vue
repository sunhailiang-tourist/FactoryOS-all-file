<script setup lang="ts">
/**
 * Ax Buddy 主视图 — WorkBuddy 中心窗 + Mock 全流程（初始版本 v0）
 */
import { computed } from 'vue'
import { buddyStore } from './mock/warehouse'
import BuddyShell from './components/BuddyShell.vue'
import BuddySidebar from './components/BuddySidebar.vue'
import PaneHome from './components/PaneHome.vue'
import PaneAgents from './components/PaneAgents.vue'
import PaneIm from './components/PaneIm.vue'
import PaneOrg from './components/PaneOrg.vue'
import PaneRoles from './components/PaneRoles.vue'
import PaneAdmin from './components/PaneAdmin.vue'

const emit = defineEmits<{
  close: []
}>()

const s = buddyStore

const subtitle = computed(() => {
  if (s.mode.value === 'personal') return '个人空间 · Mock'
  return `${s.currentEnterprise.value.name} · Mock`
})

function back() {
  emit('close')
}
</script>

<template>
  <BuddyShell :subtitle="subtitle" @close="back">
    <BuddySidebar />
    <main class="main">
      <PaneHome v-if="s.pane.value === 'home'" />
      <PaneAgents v-else-if="s.pane.value === 'agents'" />
      <PaneIm v-else-if="s.pane.value === 'im'" />
      <PaneOrg v-else-if="s.pane.value === 'org'" />
      <PaneRoles v-else-if="s.pane.value === 'roles'" />
      <PaneAdmin v-else-if="s.pane.value === 'admin'" />
    </main>

    <div class="toasts" aria-live="polite">
      <div v-for="t in s.toasts.value" :key="t.id" class="toast">{{ t.text }}</div>
    </div>
  </BuddyShell>
</template>

<style scoped>
.main {
  flex: 1;
  min-width: 0;
  min-height: 0;
  position: relative;
}

.toasts {
  position: absolute;
  right: 18px;
  bottom: 18px;
  z-index: 20;
  display: flex;
  flex-direction: column;
  gap: 8px;
  pointer-events: none;
}

.toast {
  padding: 8px 12px;
  border-radius: 8px;
  background: rgba(20, 24, 32, 0.92);
  border: 1px solid rgba(61, 186, 156, 0.35);
  font-size: 12px;
  color: #e8e6e1;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  animation: toast-in 0.28s ease both;
}

@keyframes toast-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: none;
  }
}
</style>
