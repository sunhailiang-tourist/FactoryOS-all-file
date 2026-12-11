<script setup lang="ts">
/**
 * 加号 · 工作记录选择列表（助理 / 沟通共用）
 * 未完成优先 · 按状态分组 · 快速检索
 */
import { computed, ref } from 'vue'
import { v2Store as s } from '../mock/store'
import { TASK_STATUS_LABEL } from '../mock/tasks'
import type { TaskInstance, TaskStatus } from '../mock/types'

defineProps<{
  /** im = 发到当前会话；assistant = 拉起叙事诊断 */
  mode: 'im' | 'assistant'
}>()

const emit = defineEmits<{
  pick: [taskId: string]
  back: []
}>()

const query = ref('')

const filtered = computed(() => {
  const list = s.pickableWorkRecords.value
  const q = query.value.trim().toLowerCase()
  if (!q) return list
  return list.filter((t) => {
    const hay = [
      t.title,
      t.intent,
      t.evidence,
      t.initiator,
      t.dept,
      t.approval?.who,
      ...(t.resultRefs ?? []),
    ]
      .filter(Boolean)
      .join(' ')
      .toLowerCase()
    return hay.includes(q)
  })
})

const groups = computed(() => {
  const list = filtered.value
  const order: TaskStatus[] = [
    'waiting_user',
    'waiting_approval',
    'running',
    'failed',
    'done',
    'cancelled',
  ]
  return order
    .map((st) => ({
      key: st,
      label: TASK_STATUS_LABEL[st],
      items: list.filter((t) => t.status === st),
    }))
    .filter((g) => g.items.length)
})

function statusTone(st: TaskStatus) {
  if (st === 'waiting_user') return 'me'
  if (st === 'waiting_approval' || st === 'failed') return 'warn'
  if (st === 'done') return 'ok'
  if (st === 'cancelled') return 'mute'
  return 'run'
}

function onPick(t: TaskInstance) {
  emit('pick', t.id)
}
</script>

<template>
  <div class="wr-pick">
    <header class="wr-h">
      <button type="button" class="back" @click="emit('back')">‹</button>
      <div>
        <strong>工作记录</strong>
        <em>{{ mode === 'im' ? '选一条发到当前会话' : '选一条拉起事项来龙去脉' }}</em>
      </div>
    </header>

    <label class="search">
      <input
        v-model="query"
        type="search"
        placeholder="检索标题 / 单号 / 发起人…"
        enterkeyhint="search"
      />
      <button
        v-if="query"
        type="button"
        class="clear-q"
        aria-label="清除"
        @click="query = ''"
      >
        ×
      </button>
    </label>

    <p class="hint">
      与我有关 · 未完成优先
      <template v-if="query.trim()"> · 命中 {{ filtered.length }} 条</template>
    </p>
    <div v-if="!groups.length" class="empty">
      {{ query.trim() ? '没有匹配的工作记录' : '暂无与我有关的工作记录' }}
    </div>
    <section v-for="g in groups" :key="g.key" class="grp">
      <h4>
        <i :class="statusTone(g.key)" />
        {{ g.label }}
        <span>{{ g.items.length }}</span>
      </h4>
      <button
        v-for="t in g.items"
        :key="t.id"
        type="button"
        class="row"
        @click="onPick(t)"
      >
        <div class="meta">
          <strong>{{ t.title }}</strong>
          <small>
            {{ t.dept }} · {{ t.initiator }}
            <template v-if="t.approval"> · 待 {{ t.approval.who }}</template>
          </small>
          <em>{{ t.evidence }}</em>
        </div>
        <span class="go">{{ mode === 'im' ? '发送' : '拉起' }}</span>
      </button>
    </section>
  </div>
</template>

<style scoped>
.wr-pick {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: min(360px, 52vh);
  overflow: auto;
  -webkit-overflow-scrolling: touch;
}

.wr-h {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  position: sticky;
  top: 0;
  background: #f7f7f8;
  padding-bottom: 4px;
  z-index: 1;
}

.wr-h .back {
  border: none;
  background: transparent;
  font-size: 22px;
  line-height: 1;
  color: #576b95;
  padding: 0 4px;
  cursor: pointer;
}

.wr-h strong {
  display: block;
  font-size: 15px;
  color: #111;
}

.wr-h em {
  display: block;
  margin-top: 2px;
  font-style: normal;
  font-size: 12px;
  color: #8a8a8a;
}

.search {
  position: sticky;
  top: 44px;
  z-index: 1;
  display: flex;
  align-items: center;
  background: #f7f7f8;
  padding-bottom: 2px;
}

.search input {
  width: 100%;
  box-sizing: border-box;
  padding: 9px 34px 9px 12px;
  border: 1px solid rgba(0, 0, 0, 0.08);
  border-radius: 12px;
  background: #fff;
  font-size: 14px;
  color: #111;
  outline: none;
}

.search input:focus {
  border-color: rgba(42, 111, 160, 0.4);
  box-shadow: 0 0 0 3px rgba(42, 111, 160, 0.1);
}

.clear-q {
  position: absolute;
  right: 8px;
  border: none;
  background: transparent;
  color: #8a8a8a;
  font-size: 16px;
  cursor: pointer;
  padding: 4px;
}

.hint {
  margin: 0;
  font-size: 11px;
  color: #8a949c;
  padding: 0 2px;
}

.empty {
  padding: 24px 12px;
  text-align: center;
  font-size: 13px;
  color: #8a8a8a;
  background: #fff;
  border-radius: 12px;
}

.grp h4 {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 8px 2px 6px;
  font-size: 12px;
  font-weight: 650;
  color: #5a6670;
}

.grp h4 i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #2d9a7f;
}

.grp h4 i.me {
  background: #c45c26;
}
.grp h4 i.warn {
  background: #e6a23c;
}
.grp h4 i.ok {
  background: #67c23a;
}
.grp h4 i.mute {
  background: #c0c4cc;
}
.grp h4 i.run {
  background: #409eff;
}

.grp h4 span {
  margin-left: auto;
  font-weight: 500;
  color: #a0a8b0;
}

.row {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  text-align: left;
  padding: 12px;
  border: none;
  border-radius: 14px;
  background: #fff;
  cursor: pointer;
  margin-bottom: 6px;
  box-shadow: 0 0.5px 1px rgba(0, 0, 0, 0.04);
}

.row:hover {
  background: #fafbfc;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
}

.row:active {
  transform: scale(0.99);
  background: #f3f5f7;
}

.meta {
  flex: 1;
  min-width: 0;
}

.meta strong {
  display: block;
  font-size: 14px;
  font-weight: 600;
  color: #111;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.meta small {
  display: block;
  margin-top: 3px;
  font-size: 11px;
  color: #6a757e;
}

.meta em {
  display: block;
  margin-top: 4px;
  font-style: normal;
  font-size: 12px;
  color: #8a8a8a;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.go {
  flex: none;
  font-size: 12px;
  font-weight: 650;
  color: #2a6fa0;
  padding: 6px 10px;
  border-radius: 999px;
  background: rgba(42, 111, 160, 0.08);
}
</style>
