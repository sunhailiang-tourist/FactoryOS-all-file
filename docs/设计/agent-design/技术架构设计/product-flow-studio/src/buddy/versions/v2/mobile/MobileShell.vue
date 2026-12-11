<script setup lang="ts">
/**
 * 手机壳 — 底栏按身份分流 · 侧滑抽屉 · 助理布局不动
 */
import { computed } from 'vue'
import { v2Store as s } from '../mock/store'
import type { MobileTab } from '../mock/types'
import { imStore } from '../mock/im'
import MobileChat from './MobileChat.vue'
import MobileObserve from './MobileObserve.vue'
import MobileMine from './MobileMine.vue'
import MobileDrawer from './MobileDrawer.vue'
import MobilePlaceholder from './MobilePlaceholder.vue'
import MobileImShell from './im/MobileImShell.vue'

type TabDef = { id: MobileTab; label: string; icon: string; gate?: 'observe' | 'enterprise' }

const allTabs: TabDef[] = [
  { id: 'chat', label: '助理', icon: '💬' },
  { id: 'im', label: '沟通', icon: '✉️', gate: 'enterprise' },
  { id: 'observe', label: '工作记录', icon: '📋', gate: 'observe' },
  { id: 'experts', label: '专家', icon: '✦' },
  { id: 'library', label: '资料库', icon: '📖' },
  { id: 'project', label: '项目', icon: '◈' },
]

const visibleTabs = computed(() =>
  allTabs.filter((t) => {
    if (t.gate === 'observe') return s.canSeeObserve.value
    if (t.gate === 'enterprise') return s.isEnterprise.value
    return true
  }),
)

const imUnread = computed(() => imStore.unreadTotal.value)

/** 对话详情（二级页）隐藏一级底栏；列表等一级页再显示 */
const hideTabbar = computed(
  () => s.mobileTab.value === 'im' && imStore.mobileImView.value === 'chat',
)

const clock = computed(() => {
  const d = new Date()
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${pad(d.getHours())}:${pad(d.getMinutes())}`
})

const tabCols = computed(() => visibleTabs.value.length)
</script>

<template>
  <aside class="phone-col" aria-label="手机端实时演示">
    <div class="phone-label">
      <span class="dot-live" />
      手机 App · iPhone 13 Pro Max · 实时同步
    </div>
    <div class="phone">
      <div class="bezel">
        <div class="screen">
          <div class="status">
            <span class="time">{{ clock }}</span>
            <div class="notch" aria-hidden="true" />
            <span class="sys">
              <i class="sig">▌▌▌</i>
              <i class="wifi">◉</i>
              <i class="bat">▮</i>
            </span>
          </div>

          <div class="viewport" :class="{ 'detail-full': hideTabbar }">
            <MobileChat v-if="s.mobileTab.value === 'chat'" />
            <MobileImShell v-else-if="s.mobileTab.value === 'im'" />
            <MobileObserve v-else-if="s.mobileTab.value === 'observe'" />
            <MobileMine v-else-if="s.mobileTab.value === 'mine'" />
            <MobilePlaceholder
              v-else-if="
                s.mobileTab.value === 'experts' ||
                s.mobileTab.value === 'library' ||
                s.mobileTab.value === 'project'
              "
              :tab="s.mobileTab.value"
            />
            <MobileChat v-else />
          </div>

          <nav
            v-if="!hideTabbar"
            class="tabbar"
            :style="{ gridTemplateColumns: `repeat(${tabCols}, minmax(0, 1fr))` }"
          >
            <button
              v-for="t in visibleTabs"
              :key="t.id"
              type="button"
              :class="{ on: s.mobileTab.value === t.id }"
              @click="s.setMobileTab(t.id)"
            >
              <span class="ico">{{ t.icon }}</span>
              <span class="lab">{{ t.label }}</span>
              <em v-if="t.id === 'observe' && s.blockedCount.value" class="badge">
                {{ s.blockedCount.value > 9 ? '9+' : s.blockedCount.value }}
              </em>
              <em v-else-if="t.id === 'im' && imUnread" class="badge">
                {{ imUnread > 9 ? '9+' : imUnread }}
              </em>
            </button>
          </nav>

          <div class="home-ind" aria-hidden="true" />

          <MobileDrawer v-if="s.mobileDrawerOpen.value" />
        </div>
      </div>
    </div>
    <p class="caption">阉割面：跟结果 / 轻任务 · 身份与任务跟 PC 同源</p>
  </aside>
</template>

<style scoped>
.phone-col {
  flex: 0 0 auto;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 0;
  align-self: center;
  --ios-body: 17px;
  --ios-headline: 17px;
  --ios-title3: 20px;
  --ios-subhead: 15px;
  --ios-footnote: 13px;
  --ios-caption1: 12px;
  --ios-caption2: 11px;
  --ios-callout: 16px;
  --ios-ink: #000;
  --ios-secondary: rgba(60, 60, 67, 0.6);
  --ios-tint: #2d9a7f;
  --ios-fill: #f2f2f7;
  --ios-separator: rgba(60, 60, 67, 0.12);
  font-family:
    -apple-system,
    BlinkMacSystemFont,
    'SF Pro Text',
    'SF Pro Display',
    'Helvetica Neue',
    'PingFang SC',
    sans-serif;
  -webkit-font-smoothing: antialiased;
}

.phone-label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  color: #c45c4a;
  letter-spacing: 0.02em;
}

.dot-live {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #e24b3b;
  box-shadow: 0 0 0 3px rgba(226, 75, 59, 0.22);
  animation: pulse 1.6s ease-in-out infinite;
}

@keyframes pulse {
  50% {
    opacity: 0.55;
  }
}

.phone {
  --iphone-w: 428;
  --iphone-h: 926;
  height: min(calc(92vh - 52px), 860px);
  width: calc(min(calc(92vh - 52px), 860px) * var(--iphone-w) / var(--iphone-h));
  max-width: 428px;
  flex-shrink: 0;
}

.bezel {
  width: 100%;
  height: 100%;
  border-radius: 55px;
  background: #1c1c1e;
  padding: 11px;
  box-sizing: border-box;
  box-shadow:
    inset 0 0 0 1px #3a3a3c,
    0 0 0 2px #2c2c2e,
    0 28px 60px rgba(20, 30, 40, 0.4);
}

.screen {
  position: relative;
  width: 100%;
  height: 100%;
  border-radius: 44px;
  overflow: hidden;
  background: var(--ios-fill);
  display: flex;
  flex-direction: column;
}

.status {
  position: relative;
  z-index: 3;
  flex: 0 0 auto;
  height: 44px;
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: flex-end;
  padding: 0 22px 8px;
  box-sizing: border-box;
  background: #fff;
  color: var(--ios-ink);
}

.time {
  font-size: 15px;
  font-weight: 600;
  letter-spacing: -0.2px;
  justify-self: start;
  line-height: 1;
}

.sys {
  justify-self: end;
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  font-style: normal;
  line-height: 1;
  opacity: 0.92;
}

.sys i {
  font-style: normal;
  font-size: 10px;
}

.sys .bat {
  font-size: 12px;
}

.notch {
  width: 126px;
  height: 30px;
  border-radius: 0 0 18px 18px;
  background: #1c1c1e;
  align-self: start;
  margin-top: -2px;
}

.viewport {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: var(--ios-fill);
}

.viewport.detail-full {
  /* 对话详情占满，一级底栏已隐藏 */
}

.tabbar {
  flex: 0 0 auto;
  display: grid;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: saturate(180%) blur(16px);
  border-top: 0.5px solid var(--ios-separator);
  padding: 4px 0 2px;
  min-height: 49px;
}

.tabbar button {
  position: relative;
  border: none;
  background: transparent;
  padding: 2px 4px 4px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1px;
  cursor: pointer;
  color: var(--ios-secondary);
}

.tabbar button.on {
  color: var(--ios-tint);
}

.ico {
  font-size: 18px;
  line-height: 22px;
  height: 22px;
}

.lab {
  font-size: 10px;
  font-weight: 500;
  letter-spacing: -0.08px;
  line-height: 12px;
}

.badge {
  position: absolute;
  top: 0;
  left: calc(50% + 8px);
  min-width: 16px;
  height: 16px;
  padding: 0 4px;
  border-radius: 8px;
  background: #ff3b30;
  color: #fff;
  font-size: 11px;
  font-style: normal;
  font-weight: 600;
  line-height: 16px;
  text-align: center;
}

.home-ind {
  width: 134px;
  height: 5px;
  border-radius: 3px;
  background: #000;
  opacity: 0.18;
  margin: 6px auto 8px;
}

.caption {
  margin: 0;
  max-width: 320px;
  text-align: center;
  font-size: 11px;
  line-height: 1.4;
  color: #8a949c;
}
</style>
