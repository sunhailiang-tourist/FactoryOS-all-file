<script setup lang="ts">
/**
 * 消息面板 — 钉钉式会话列表 + 聊天
 */
import { buddyStore } from '../mock/warehouse'

const s = buddyStore
</script>

<template>
  <div class="im">
    <aside class="threads">
      <h3>消息</h3>
      <button
        v-for="t in s.imThreads"
        :key="t.id"
        type="button"
        class="thread"
        :class="{ on: s.selectedImId.value === t.id }"
        @click="s.openIm(t.id)"
      >
        <div class="row">
          <strong>{{ t.title }}</strong>
          <em v-if="t.unread">{{ t.unread }}</em>
        </div>
        <p>{{ t.preview }}</p>
        <span class="kind">{{ t.kind === 'group' ? '群' : '单聊' }}</span>
      </button>
    </aside>

    <section class="chat">
      <header>
        <h3>{{ s.selectedIm.value.title }}</h3>
      </header>
      <div class="msgs">
        <div
          v-for="m in s.selectedIm.value.messages"
          :key="m.id"
          class="bubble"
          :class="m.role"
        >
          <p>{{ m.text }}</p>
          <time>{{ m.at }}</time>
        </div>
      </div>
      <form class="composer" @submit.prevent="s.sendIm()">
        <input v-model="s.imDraft.value" placeholder="发消息（Mock）…" maxlength="200" />
        <button type="submit">发送</button>
      </form>
    </section>
  </div>
</template>

<style scoped>
.im {
  display: flex;
  height: 100%;
}

.threads {
  width: 240px;
  flex: none;
  overflow: auto;
  padding: 14px 10px;
  border-right: 1px solid rgba(255, 255, 255, 0.07);
}

.threads h3,
.chat header h3 {
  margin: 0 0 10px;
  font-size: 13px;
}

.thread {
  display: block;
  width: 100%;
  text-align: left;
  padding: 10px;
  margin-bottom: 4px;
  border-radius: 10px;
  position: relative;
}

.thread.on {
  background: rgba(91, 141, 239, 0.12);
}

.row {
  display: flex;
  justify-content: space-between;
  margin-bottom: 4px;
}

.row strong {
  font-size: 12px;
}

.row em {
  font-style: normal;
  font-size: 10px;
  background: #e07a5f;
  color: #0b0d12;
  padding: 0 5px;
  border-radius: 99px;
}

.thread p {
  margin: 0;
  font-size: 11px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.kind {
  position: absolute;
  right: 10px;
  bottom: 8px;
  font-size: 9px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
}

.chat {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.chat header {
  padding: 14px 18px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.07);
}

.msgs {
  flex: 1;
  overflow: auto;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.bubble {
  max-width: 80%;
  padding: 9px 12px;
  border-radius: 12px;
  font-size: 13px;
}

.bubble p {
  margin: 0;
}

.bubble time {
  display: block;
  margin-top: 4px;
  font-size: 10px;
  opacity: 0.35;
}

.bubble.user {
  align-self: flex-end;
  background: rgba(91, 141, 239, 0.22);
}

.bubble.agent {
  align-self: flex-start;
  background: rgba(255, 255, 255, 0.06);
}

.bubble.system {
  align-self: center;
  font-size: 11px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
}

.composer {
  display: flex;
  gap: 8px;
  padding: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.07);
}

.composer input {
  flex: 1;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: #12151c;
  color: #e8e6e1;
}

.composer button {
  padding: 0 16px;
  border-radius: 8px;
  background: #5b8def;
  color: #fff;
  font-weight: 600;
  font-size: 12px;
}
</style>
