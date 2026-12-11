<script setup lang="ts">
/**
 * 手机侧滑抽屉 — 对齐 ChatGPT 图1：新建任务 · 会话历史 · 个人中心
 * 不改助理主聊布局，仅覆盖层
 */
import { computed } from 'vue'
import { v2Store as s } from '../mock/store'

const emit = defineEmits<{ close: [] }>()

/** 本月实质会话（空「新会话」不进列表） */
const monthThreads = computed(() => {
  const start = new Date()
  start.setDate(1)
  start.setHours(0, 0, 0, 0)
  const t0 = start.getTime()
  return s.visibleThreads.value.filter((t) => t.updatedAt >= t0)
})

function onNewTask() {
  s.newThread()
}

function onPick(id: string) {
  s.selectThread(id)
  emit('close')
}

function goMine() {
  s.setMobileTab('mine')
  emit('close')
}

function onBackdrop() {
  s.closeMobileDrawer()
  emit('close')
}
</script>

<template>
  <div class="drawer-root" role="dialog" aria-label="菜单">
    <button type="button" class="backdrop" aria-label="关闭菜单" @click="onBackdrop" />
    <aside class="panel">
      <div class="top">
        <button type="button" class="workspace" disabled>
          {{ s.isEnterprise.value ? s.myDept.value : '个人空间' }}
          <span class="chev">▾</span>
        </button>
        <button type="button" class="new-btn" @click="onNewTask">
          <span class="plus">＋</span>
          新建任务
        </button>
      </div>

      <div class="hist">
        <div class="hist-head">
          <span>本月</span>
          <span class="hist-ico" aria-hidden="true">☰</span>
        </div>
        <div class="hist-list">
          <button
            v-for="t in monthThreads"
            :key="t.id"
            type="button"
            class="hist-item"
            :class="{ on: t.id === s.activeThreadId.value }"
            @click="onPick(t.id)"
          >
            {{ t.title }}
          </button>
          <p v-if="!monthThreads.length" class="empty">
            {{ s.isFreshThread() ? '直接在对话里开始即可' : '暂无任务' }}
          </p>
        </div>
      </div>

      <div class="foot">
        <button type="button" class="profile" @click="goMine">
          <span class="av">{{ s.meName.value.slice(0, 1) }}</span>
          <div class="meta">
            <strong>{{ s.meName.value }}</strong>
            <small>
              个人中心
              <template v-if="s.isEnterprise.value">
                · {{ s.orgRoleLabel.value }}
              </template>
            </small>
          </div>
        </button>
      </div>
    </aside>
  </div>
</template>

<style scoped>
.drawer-root {
  position: absolute;
  inset: 0;
  z-index: 40;
  overflow: hidden;
}

.backdrop {
  position: absolute;
  inset: 0;
  border: none;
  background: rgba(0, 0, 0, 0);
  cursor: pointer;
  animation: dim-in 0.28s cubic-bezier(0.32, 0.72, 0, 1) forwards;
}

@keyframes dim-in {
  to {
    background: rgba(0, 0, 0, 0.36);
  }
}

.panel {
  position: absolute;
  top: 0;
  left: 0;
  bottom: 0;
  width: min(78%, 320px);
  background: #f7f7f8;
  display: flex;
  flex-direction: column;
  box-shadow: 4px 0 24px rgba(0, 0, 0, 0.14);
  transform: translateX(-100%);
  animation: push-in 0.32s cubic-bezier(0.32, 0.72, 0, 1) forwards;
  will-change: transform;
}

@keyframes push-in {
  from {
    transform: translateX(-100%);
  }
  to {
    transform: translateX(0);
  }
}

.top {
  padding: 12px 14px 10px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.workspace {
  align-self: flex-start;
  border: none;
  background: transparent;
  font-size: 15px;
  font-weight: 600;
  color: #111;
  padding: 4px 2px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.chev {
  font-size: 11px;
  color: #8a8a8a;
}

.new-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  height: 44px;
  border-radius: 999px;
  border: 1px solid rgba(0, 0, 0, 0.14);
  background: #fff;
  font-size: 16px;
  font-weight: 600;
  color: #111;
  cursor: pointer;
}

.plus {
  font-size: 18px;
  line-height: 1;
}

.hist {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: 4px 10px 8px;
}

.hist-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 8px 8px;
  font-size: 13px;
  font-weight: 600;
  color: #8a8a8a;
}

.hist-ico {
  font-size: 12px;
  opacity: 0.5;
}

.hist-list {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.hist-item {
  text-align: left;
  padding: 12px 14px;
  border: none;
  border-radius: 12px;
  background: transparent;
  font-size: 15px;
  color: #111;
  cursor: pointer;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.hist-item.on {
  background: rgba(0, 0, 0, 0.06);
  font-weight: 600;
}

.empty {
  margin: 16px 8px;
  font-size: 13px;
  color: #a8a8a8;
}

.foot {
  padding: 10px 12px 18px;
  border-top: 0.5px solid rgba(0, 0, 0, 0.08);
  background: #f7f7f8;
}

.profile {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px;
  border: none;
  border-radius: 14px;
  background: transparent;
  text-align: left;
  cursor: pointer;
}

.profile:active {
  background: rgba(0, 0, 0, 0.04);
}

.av {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: #2d9a7f;
  color: #fff;
  font-size: 16px;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.meta {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.meta strong {
  font-size: 15px;
  font-weight: 600;
  color: #111;
}

.meta small {
  font-size: 12px;
  color: #8a8a8a;
}
</style>
