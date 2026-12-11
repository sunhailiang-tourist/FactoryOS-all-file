<script setup lang="ts">
/**
 * 工作台首页 — 个人/企业入口卡
 */
import { ref } from 'vue'
import { buddyStore } from '../mock/warehouse'

const s = buddyStore
const note = ref('')

function submitNote() {
  s.addPersonalNote(note.value)
  note.value = ''
}
</script>

<template>
  <div class="home">
    <header class="hero">
      <p class="kicker">{{ s.mode.value === 'personal' ? '个人空间' : '企业工作台' }}</p>
      <h2>
        {{
          s.mode.value === 'personal'
            ? '你好，这是你的 Ax Buddy'
            : s.currentEnterprise.value.name
        }}
      </h2>
      <p class="lead">
        {{
          s.mode.value === 'personal'
            ? '个人待办与轻 Agent；切到企业后可走组织 / 角色台 / 企业码。'
            : `${s.currentEnterprise.value.industry} · ${s.currentEnterprise.value.memberCount} 人 · Mock 全流程可点`
        }}
      </p>
    </header>

    <div v-if="s.mode.value === 'enterprise'" class="grid">
      <button type="button" class="card" @click="s.pane.value = 'agents'">
        <span class="tag">Agent</span>
        <strong>办公 Agent</strong>
        <p>OA / 财务 / MES · 待确认动作卡</p>
      </button>
      <button type="button" class="card" @click="s.pane.value = 'im'">
        <span class="tag">IM</span>
        <strong>消息</strong>
        <p>{{ s.unreadTotal.value }} 条未读 · 钉钉式会话</p>
      </button>
      <button type="button" class="card" @click="s.pane.value = 'org'">
        <span class="tag">组织</span>
        <strong>通讯录</strong>
        <p>点人即可发起会话</p>
      </button>
      <button type="button" class="card" @click="s.pane.value = 'roles'">
        <span class="tag">角色</span>
        <strong>OA · 财务 · MES</strong>
        <p>按角色看制造办公任务</p>
      </button>
      <button type="button" class="card wide" @click="s.pane.value = 'admin'">
        <span class="tag">管理</span>
        <strong>企业码 / 邀请</strong>
        <p>展示邀请码 · 扫码加入另一家（Mock）</p>
      </button>
    </div>

    <div v-else class="personal">
      <ul>
        <li v-for="n in s.personalNotes.value" :key="n.id">{{ n.text }}</li>
      </ul>
      <form class="note-form" @submit.prevent="submitNote">
        <input v-model="note" placeholder="记一条个人待办…" maxlength="80" />
        <button type="submit">添加</button>
      </form>
      <button type="button" class="linkish" @click="s.setMode('enterprise')">
        → 进入企业工作台
      </button>
    </div>
  </div>
</template>

<style scoped>
.home {
  padding: 22px 24px;
  overflow: auto;
  height: 100%;
}

.kicker {
  margin: 0 0 6px;
  font-size: 10px;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: rgba(61, 186, 156, 0.85);
}

h2 {
  margin: 0 0 8px;
  font-family: 'Instrument Serif', Georgia, serif;
  font-weight: 400;
  font-size: 26px;
}

.lead {
  margin: 0 0 22px;
  font-size: 13px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
  max-width: 42em;
}

.grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.card {
  text-align: left;
  padding: 14px 16px;
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(255, 255, 255, 0.03);
  transition: border-color 0.2s, transform 0.2s;
}

.card:hover {
  border-color: rgba(61, 186, 156, 0.45);
  transform: translateY(-1px);
}

.card.wide {
  grid-column: 1 / -1;
}

.tag {
  display: inline-block;
  font-size: 10px;
  color: rgba(91, 141, 239, 0.9);
  margin-bottom: 6px;
}

.card strong {
  display: block;
  font-size: 14px;
  margin-bottom: 4px;
}

.card p {
  margin: 0;
  font-size: 12px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
}

.personal ul {
  margin: 0 0 14px;
  padding: 0;
  list-style: none;
}

.personal li {
  padding: 10px 12px;
  margin-bottom: 6px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.04);
  font-size: 13px;
}

.note-form {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
}

.note-form input {
  flex: 1;
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: #12151c;
  color: #e8e6e1;
}

.note-form button {
  padding: 8px 14px;
  border-radius: 8px;
  background: #3dba9c;
  color: #0b0d12;
  font-weight: 600;
  font-size: 12px;
}

.linkish {
  font-size: 13px;
  color: #5b8def;
}
</style>
