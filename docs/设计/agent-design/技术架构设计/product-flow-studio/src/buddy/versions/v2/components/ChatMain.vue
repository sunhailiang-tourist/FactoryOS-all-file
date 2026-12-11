<script setup lang="ts">
/**
 * 第二版对话主场 — ChatGPT 式多模态输入
 */
import { nextTick, ref, watch } from 'vue'
import { v2Store as s } from '../mock/store'
import MessageBubble from './MessageBubble.vue'
import ChatComposer from './ChatComposer.vue'

const listEl = ref<HTMLElement | null>(null)

watch(
  () => s.activeThread.value.messages.length,
  async () => {
    if (s.focusMessageId.value) return
    await nextTick()
    if (listEl.value) listEl.value.scrollTop = listEl.value.scrollHeight
  },
)

watch(
  () => s.focusMessageId.value,
  async (id) => {
    if (!id) return
    await nextTick()
    const el = listEl.value?.querySelector(`[data-mid="${id}"]`) as HTMLElement | null
    if (el) {
      el.scrollIntoView({ block: 'center', behavior: 'smooth' })
    }
  },
)

function scrollBottom() {
  if (listEl.value) listEl.value.scrollTop = listEl.value.scrollHeight
}
</script>

<template>
  <section class="chat">
    <header class="chat-head">
      <div>
        <h2>{{ s.activeThread.value.title }}</h2>
        <p class="meta">
          {{ s.accountLabel.value }}
          <template v-if="s.isEnterprise.value"> · {{ s.orgRoleLabel.value }}</template>
          · {{ s.jobLabel.value }}
        </p>
      </div>
    </header>

    <div class="today">
      <div class="today-label">
        <span>今日相关任务</span>
        <div v-if="s.canSeeObserve.value" class="today-actions">
          <button type="button" class="ghost" @click="s.openObserveHistory()">
            历史 · 按日期
          </button>
        </div>
        <span v-else class="today-hint">进度直接问助理</span>
      </div>
      <div v-if="s.todaySummaryTasks.value.length" class="today-chips">
        <button
          v-for="t in s.todaySummaryTasks.value"
          :key="t.id"
          type="button"
          class="tchip"
          @click="s.canSeeObserve.value ? s.openTask(t.id) : s.sendText(`查看任务进度：${t.title}`)"
        >
          <em :class="'st-' + t.status">{{ s.TASK_STATUS_LABEL[t.status] }}</em>
          {{ t.title }}
        </button>
      </div>
      <p v-else class="today-empty">
        {{ s.canSeeObserve.value ? '今日暂无任务 · 可查历史或按日期回看' : '今日暂无任务 · 直接说你要办的事' }}
      </p>
    </div>

    <div ref="listEl" class="msgs">
      <div
        v-for="m in s.activeThread.value.messages"
        :key="m.id"
        class="msg-row"
        :class="[m.role, { focus: m.id === s.focusMessageId.value }]"
        :data-mid="m.id"
      >
        <MessageBubble :message="m" tone="pc" />
      </div>
    </div>

    <div class="dock-area">
      <button type="button" class="scroll-fab" aria-label="滚到底" @click="scrollBottom">
        <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M6 9l6 6 6-6" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
      </button>
      <ChatComposer tone="pc" />
    </div>
  </section>
</template>

<style scoped>
.chat {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: #fff;
}

.chat-head {
  padding: 14px 20px 10px;
  border-bottom: 0.5px solid rgba(0, 0, 0, 0.06);
  background: #fff;
}

.chat-head h2 {
  margin: 0;
  font-size: 16px;
  color: #111;
  font-weight: 600;
}

.meta {
  margin: 4px 0 0;
  font-size: 12px;
  color: #8a8a8a;
}

.today {
  padding: 8px 16px 10px;
  border-bottom: 0.5px solid rgba(0, 0, 0, 0.05);
  background: #fafafa;
}

.today-label {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
  font-size: 11px;
  color: #8a8a8a;
}

.today-label button {
  color: #10a37f;
  font-size: 11px;
  font-weight: 600;
  border: none;
  background: transparent;
  cursor: pointer;
}

.today-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.today-actions .ghost {
  color: #8a8a8a;
  font-weight: 500;
}

.today-empty {
  margin: 0;
  font-size: 12px;
  color: #a8a8a8;
}

.today-hint {
  font-size: 11px;
  color: #a8a8a8;
}

.today-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.tchip {
  max-width: 100%;
  padding: 5px 8px;
  border-radius: 8px;
  background: #fff;
  border: 0.5px solid rgba(0, 0, 0, 0.08);
  font-size: 11.5px;
  color: #333;
  text-align: left;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  cursor: pointer;
}

.tchip em {
  margin-right: 4px;
  font-style: normal;
  font-size: 10px;
  font-weight: 650;
  padding: 1px 5px;
  border-radius: 4px;
}

.tchip .st-waiting_approval {
  background: rgba(224, 122, 95, 0.18);
  color: #9a3d28;
}
.tchip .st-waiting_user {
  background: rgba(201, 162, 39, 0.18);
  color: #7a5a10;
}
.tchip .st-running {
  background: rgba(91, 141, 239, 0.16);
  color: #2a4f9e;
}
.tchip .st-done {
  background: rgba(16, 163, 127, 0.14);
  color: #0d8a6a;
}
.tchip .st-failed {
  background: rgba(226, 85, 85, 0.14);
  color: #a03030;
}
.tchip .st-cancelled {
  background: rgba(90, 100, 110, 0.12);
  color: #5a6670;
}

.msgs {
  flex: 1;
  overflow: auto;
  padding: 18px 20px 8px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  background: #fff;
}

.msg-row {
  display: flex;
}

.msg-row.focus {
  outline: 2px solid rgba(42, 111, 160, 0.45);
  outline-offset: 4px;
  border-radius: 12px;
  background: rgba(42, 111, 160, 0.06);
  padding: 4px;
}

.msg-row.user {
  justify-content: flex-end;
}

.msg-row.assistant,
.msg-row.system {
  justify-content: flex-start;
}

.dock-area {
  position: relative;
  padding-top: 4px;
}

.scroll-fab {
  position: absolute;
  top: -18px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 2;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 0.5px solid rgba(0, 0, 0, 0.1);
  background: #fff;
  color: #555;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}
</style>
