<script setup lang="ts">
/**
 * 手机 · 助理 — ChatGPT 式多模态底栏
 */
import { nextTick, ref, watch } from 'vue'
import { v2Store as s } from '../mock/store'
import MessageBubble from '../components/MessageBubble.vue'
import ChatComposer from '../components/ChatComposer.vue'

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
    el?.scrollIntoView({ block: 'center', behavior: 'smooth' })
  },
)
</script>

<template>
  <section class="m-chat">
    <header class="nav">
      <button type="button" class="nav-ico" aria-label="菜单" @click="s.openMobileDrawer()">
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8">
          <path d="M4 7h16M4 12h12M4 17h16" stroke-linecap="round" />
        </svg>
      </button>
      <button type="button" class="plus-pill" disabled>
        Buddy
      </button>
      <button
        type="button"
        class="nav-ico"
        aria-label="拍照问"
        @click="s.sendImage({ source: 'camera' })"
      >
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.6">
          <circle cx="12" cy="12" r="3.2" />
          <circle cx="12" cy="12" r="7.5" stroke-dasharray="2.2 2.8" />
        </svg>
      </button>
    </header>

    <div v-if="s.todaySummaryTasks.value.length" class="strip tasks">
      <button
        v-for="t in s.todaySummaryTasks.value.slice(0, 4)"
        :key="t.id"
        type="button"
        class="chip task"
        @click="s.canSeeObserve.value ? s.openTask(t.id) : s.sendText(`查看任务进度：${t.title}`)"
      >
        <em :class="'st-' + t.status">{{ s.TASK_STATUS_LABEL[t.status] }}</em>
        {{ t.title }}
      </button>
    </div>

    <div ref="listEl" class="msgs">
      <div
        v-for="m in s.activeThread.value.messages"
        :key="m.id"
        class="row"
        :class="[m.role, { focus: m.id === s.focusMessageId.value }]"
        :data-mid="m.id"
      >
        <MessageBubble :message="m" tone="ios" />
      </div>
    </div>

    <ChatComposer tone="ios" :show-think="false" />
  </section>
</template>

<style scoped>
.m-chat {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: #fff;
  font-family: inherit;
  color: #000;
  position: relative;
}

.nav {
  position: relative;
  z-index: 10;
  display: grid;
  grid-template-columns: 40px 1fr 40px;
  align-items: center;
  padding: 4px 10px 8px;
  background: #fff;
}

.nav-ico {
  width: 36px;
  height: 36px;
  border: none;
  border-radius: 50%;
  background: transparent;
  color: #111;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.plus-pill {
  justify-self: center;
  padding: 6px 14px;
  border: none;
  border-radius: 999px;
  background: rgba(168, 140, 220, 0.18);
  color: #5b3f8a;
  font-size: 14px;
  font-weight: 600;
  letter-spacing: -0.2px;
}

.strip {
  display: flex;
  gap: 8px;
  padding: 8px 12px;
  overflow-x: auto;
  background: #f7f7f8;
  -webkit-overflow-scrolling: touch;
}

.chip {
  flex: 0 0 auto;
  padding: 8px 12px;
  border-radius: 16px;
  border: none;
  background: #fff;
  box-shadow: 0 0.5px 1px rgba(0, 0, 0, 0.06);
  font-size: 13px;
  line-height: 18px;
  color: #000;
  text-align: left;
  white-space: nowrap;
  cursor: pointer;
}

.chip.task {
  max-width: 168px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.chip em {
  font-style: normal;
  margin-right: 4px;
  font-size: 12px;
  font-weight: 600;
  color: #10a37f;
}

.chip .st-blocked,
.chip .st-failed {
  color: #ff3b30;
}

.msgs {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 12px 12px 8px;
  display: flex;
  flex-direction: column;
  gap: 14px;
  background: #fff;
}

.row {
  display: flex;
}

.row.focus {
  outline: 2px solid rgba(42, 111, 160, 0.4);
  outline-offset: 3px;
  border-radius: 14px;
  background: rgba(42, 111, 160, 0.06);
  padding: 4px;
}

.row.user {
  justify-content: flex-end;
}

.row.assistant {
  justify-content: flex-start;
}
</style>
