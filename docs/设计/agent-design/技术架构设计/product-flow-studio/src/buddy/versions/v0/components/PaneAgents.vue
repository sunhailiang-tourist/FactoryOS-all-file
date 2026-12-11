<script setup lang="ts">
/**
 * 办公 Agent 面板 — 列表 + 对话 + 确认卡
 */
import { buddyStore } from '../mock/warehouse'

const s = buddyStore

const statusLabel: Record<string, string> = {
  idle: '空闲',
  running: '运行中',
  needs_confirm: '待确认',
}
</script>

<template>
  <div class="agents">
    <aside class="list">
      <h3>办公 Agent</h3>
      <button
        v-for="a in s.agents"
        :key="a.id"
        type="button"
        class="row"
        :class="{ on: s.selectedAgentId.value === a.id }"
        @click="s.openAgent(a.id)"
      >
        <div class="top">
          <strong>{{ a.name }}</strong>
          <span class="st" :data-s="a.status">{{ statusLabel[a.status] }}</span>
        </div>
        <p>{{ a.tagline }}</p>
        <small>{{ a.lastHint }}</small>
      </button>
    </aside>

    <section class="chat">
      <header>
        <div>
          <h3>{{ s.selectedAgent.value.name }}</h3>
          <p>{{ s.selectedAgent.value.tagline }}</p>
        </div>
        <span class="domain">{{ s.LANE_LABEL[s.selectedAgent.value.domain] }}</span>
      </header>

      <div class="msgs">
        <div
          v-for="m in s.agentChat.value"
          :key="m.id"
          class="bubble"
          :class="m.role"
        >
          <p>{{ m.text }}</p>
          <time>{{ m.at }}</time>
          <button
            v-if="m.confirm && !m.confirm.done"
            type="button"
            class="confirm"
            @click="s.confirmAgentAction(m.id)"
          >
            {{ m.confirm.label }}
          </button>
          <span v-else-if="m.confirm?.done" class="done">已确认</span>
        </div>
      </div>

      <form class="composer" @submit.prevent="s.sendAgentMessage()">
        <input
          v-model="s.draft.value"
          placeholder="对 Agent 说一句（Mock）…"
          maxlength="200"
        />
        <button type="submit">发送</button>
      </form>
    </section>
  </div>
</template>

<style scoped>
.agents {
  display: flex;
  height: 100%;
  min-height: 0;
}

.list {
  width: 240px;
  flex: none;
  overflow: auto;
  padding: 14px 10px;
  border-right: 1px solid rgba(255, 255, 255, 0.07);
}

.list h3,
.chat header h3 {
  margin: 0 0 10px;
  font-size: 13px;
  font-weight: 600;
}

.row {
  display: block;
  width: 100%;
  text-align: left;
  padding: 10px;
  margin-bottom: 6px;
  border-radius: 10px;
  border: 1px solid transparent;
  background: transparent;
}

.row.on {
  background: rgba(61, 186, 156, 0.1);
  border-color: rgba(61, 186, 156, 0.25);
}

.top {
  display: flex;
  justify-content: space-between;
  gap: 6px;
  margin-bottom: 4px;
}

.top strong {
  font-size: 12px;
}

.st {
  font-size: 10px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
}

.st[data-s='needs_confirm'] {
  color: #e07a5f;
}

.st[data-s='running'] {
  color: #5b8def;
}

.row p {
  margin: 0 0 4px;
  font-size: 11px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
}

.row small {
  font-size: 10px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
}

.chat {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.chat header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 14px 18px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.07);
}

.chat header p {
  margin: 4px 0 0;
  font-size: 12px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
}

.domain {
  font-size: 11px;
  padding: 4px 8px;
  border-radius: 99px;
  background: rgba(91, 141, 239, 0.15);
  color: #8eb4ff;
}

.msgs {
  flex: 1;
  overflow: auto;
  padding: 16px 18px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.bubble {
  max-width: 88%;
  padding: 10px 12px;
  border-radius: 12px;
  font-size: 13px;
  line-height: 1.45;
}

.bubble p {
  margin: 0;
}

.bubble time {
  display: block;
  margin-top: 6px;
  font-size: 10px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
}

.bubble.user {
  align-self: flex-end;
  background: rgba(61, 186, 156, 0.18);
}

.bubble.agent {
  align-self: flex-start;
  background: rgba(255, 255, 255, 0.06);
}

.bubble.system {
  align-self: center;
  background: transparent;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
  font-size: 12px;
  text-align: center;
}

.confirm {
  margin-top: 10px;
  padding: 7px 12px;
  border-radius: 8px;
  background: #3dba9c;
  color: #0b0d12;
  font-size: 12px;
  font-weight: 600;
}

.done {
  display: inline-block;
  margin-top: 8px;
  font-size: 11px;
  color: #6bcb8a;
}

.composer {
  display: flex;
  gap: 8px;
  padding: 12px 14px;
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
  font-size: 12px;
  font-weight: 600;
}
</style>
