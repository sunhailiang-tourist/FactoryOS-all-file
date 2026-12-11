<script setup lang="ts">
/**
 * 工作观测 — 任务中心 · 视野 × 日期 · 单据号仅作账本引用
 */
import { computed } from 'vue'
import { v2Store as s } from '../mock/store'
import { TASK_STATUS_LABEL } from '../mock/tasks'
import type { DateRangePreset, ObserveScope, TaskInstance, TaskStatus } from '../mock/types'

const DATE_PRESETS: { id: DateRangePreset; label: string }[] = [
  { id: 'today', label: '今日' },
  { id: '7d', label: '近 7 天' },
  { id: '30d', label: '近 30 天' },
  { id: 'all', label: '全部历史' },
  { id: 'custom', label: '自定义' },
]

const SCOPE_LABEL: Record<ObserveScope, string> = {
  self: '与我相关',
  dept: '本部门',
  company: '公司',
}

const rows = computed(() => s.filteredVisibleTasks.value)

const selected = computed(
  () => s.tasks.value.find((t) => t.id === s.selectedTaskId.value) ?? null,
)

const showCompanyDrill = computed(() => s.canDrillDown.value && !s.drillPerson.value)

const drillChips = computed(() => {
  if (s.isCompanyObserver.value && s.observeScope.value === 'company') {
    if (s.drillDept.value) return s.companyPeople.value
    return s.drillDeptOptions.value
  }
  if (s.orgRole.value === 'dept_lead' && s.observeScope.value === 'dept') {
    return s.companyPeople.value
  }
  return [] as string[]
})

const drillChipMode = computed(() => {
  if (
    s.isCompanyObserver.value &&
    s.observeScope.value === 'company' &&
    !s.drillDept.value
  ) {
    return 'dept' as const
  }
  return 'person' as const
})

const drillHint = computed(() => {
  if (s.drillPerson.value) return `已定位到个人 · ${s.drillPerson.value}`
  if (s.isCompanyObserver.value && !s.drillDept.value) return '点选部门下钻'
  if (s.isCompanyObserver.value) return '点选员工下钻'
  return '点选本部门员工下钻'
})

function pickScope(scope: ObserveScope) {
  s.setObserveScope(scope)
}

function pickRange(preset: DateRangePreset) {
  if (preset === 'custom') {
    const today = new Date()
    const pad = (n: number) => String(n).padStart(2, '0')
    const to = `${today.getFullYear()}-${pad(today.getMonth() + 1)}-${pad(today.getDate())}`
    const fromD = new Date(today.getTime() - 6 * 24 * 60 * 60 * 1000)
    const from = `${fromD.getFullYear()}-${pad(fromD.getMonth() + 1)}-${pad(fromD.getDate())}`
    s.setCustomDateRange(s.customFrom.value || from, s.customTo.value || to)
    return
  }
  s.setDateRange(preset)
}

function onCustomChange() {
  if (s.customFrom.value && s.customTo.value) {
    s.setCustomDateRange(s.customFrom.value, s.customTo.value)
  }
}

function pickTask(t: TaskInstance) {
  s.selectedTaskId.value = t.id
}

function statusClass(st: TaskStatus) {
  return `st-${st}`
}

function fmtTime(ts: number) {
  const d = new Date(ts)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}
</script>

<template>
  <section class="observe">
    <header class="obs-head">
      <div>
        <h2>工作记录</h2>
        <p class="meta">
          {{ s.orgRoleLabel.value }} · {{ s.meName.value }} · {{ s.myDept.value }} · 待处理
          {{ s.blockedCount.value }} · {{ s.dateRangeLabel.value }}
          <template v-if="s.drillPathLabel.value"> · {{ s.drillPathLabel.value }}</template>
        </p>
      </div>
      <div class="scopes">
        <button
          v-for="scope in s.allowedScopes.value"
          :key="scope"
          type="button"
          :class="{ on: s.observeScope.value === scope }"
          @click="pickScope(scope)"
        >
          {{ SCOPE_LABEL[scope] }}
        </button>
      </div>
    </header>

    <div v-if="s.canDrillDown.value" class="drill-bar">
      <button
        v-if="s.drillPerson.value || (s.isCompanyObserver.value && s.drillDept.value)"
        type="button"
        class="up"
        @click="s.drillUp()"
      >
        ← 上一级
      </button>
      <span class="date-label">下钻</span>
      <template v-if="showCompanyDrill">
        <button
          v-for="chip in drillChips"
          :key="chip"
          type="button"
          @click="drillChipMode === 'dept' ? s.drillToDept(chip) : s.drillToPerson(chip)"
        >
          {{ chip }}
        </button>
        <span v-if="!drillChips.length" class="hint">无可下钻节点</span>
        <span v-else class="hint">{{ drillHint }}</span>
      </template>
      <span v-else class="hint">{{ drillHint }}</span>
    </div>

    <div class="date-bar">
      <span class="date-label">日期</span>
      <button
        v-for="p in DATE_PRESETS"
        :key="p.id"
        type="button"
        :class="{ on: s.dateRange.value === p.id }"
        @click="pickRange(p.id)"
      >
        {{ p.label }}
      </button>
      <div v-if="s.dateRange.value === 'custom'" class="custom-range">
        <input v-model="s.customFrom.value" type="date" @change="onCustomChange" />
        <span>—</span>
        <input v-model="s.customTo.value" type="date" @change="onCustomChange" />
      </div>
    </div>

    <div class="filters">
      <label class="search">
        <span class="sr">检索</span>
        <input
          v-model="s.taskSearchQuery.value"
          type="search"
          placeholder="检索标题 / 单号 / 发起人 / 证据…"
          enterkeyhint="search"
        />
        <button
          v-if="s.taskSearchQuery.value"
          type="button"
          class="clear-q"
          aria-label="清除"
          @click="s.taskSearchQuery.value = ''"
        >
          ×
        </button>
      </label>
      <button
        type="button"
        :class="{ on: s.statusFilter.value === 'all' }"
        @click="s.setStatusFilter('all')"
      >
        全部状态
      </button>
      <button
        v-for="(label, key) in TASK_STATUS_LABEL"
        :key="key"
        type="button"
        :class="{ on: s.statusFilter.value === key }"
        @click="s.setStatusFilter(key as TaskStatus)"
      >
        {{ label }}
      </button>
    </div>

    <div class="split">
      <div class="list">
        <button
          v-for="t in rows"
          :key="t.id"
          type="button"
          class="row"
          :class="{ on: t.id === s.selectedTaskId.value }"
          @click="pickTask(t)"
        >
          <div class="row-top">
            <span class="title">{{ t.title }}</span>
            <span class="badge" :class="statusClass(t.status)">{{
              TASK_STATUS_LABEL[t.status]
            }}</span>
          </div>
          <div class="row-sub">
            <span>{{ t.initiator }} · {{ t.dept }}</span>
            <span>{{ fmtTime(t.updatedAt) }}</span>
          </div>
          <div v-if="t.approval" class="row-ap">
            卡点：{{ t.approval.who }} · {{ t.approval.rule }}
          </div>
          <div v-if="t.resultRefs?.length" class="row-ref">
            账本 {{ t.resultRefs.join(' · ') }}
          </div>
        </button>
        <p v-if="!rows.length" class="empty">
          {{
            s.taskSearchQuery.value.trim()
              ? '没有匹配的工作记录'
              : '当前日期与状态下无任务'
          }}
        </p>
      </div>

      <aside v-if="selected" class="detail">
        <h3>{{ selected.title }}</h3>
        <p class="ev">{{ selected.evidence }}</p>
        <dl>
          <dt>状态</dt>
          <dd>
            <span class="badge" :class="statusClass(selected.status)">{{
              TASK_STATUS_LABEL[selected.status]
            }}</span>
          </dd>
          <dt>意图</dt>
          <dd>{{ selected.intent }}</dd>
          <dt>发起</dt>
          <dd>{{ selected.initiator }}</dd>
          <dt>部门</dt>
          <dd>{{ selected.dept }}</dd>
          <template v-if="selected.approval">
            <dt>审批</dt>
            <dd>{{ selected.approval.who }} · {{ selected.approval.rule }}</dd>
          </template>
          <template v-if="selected.resultRefs?.length">
            <dt>账本引用</dt>
            <dd class="refs">{{ selected.resultRefs.join(' · ') }}</dd>
          </template>
        </dl>
        <button
          type="button"
          class="resume"
          @click="s.resumeTaskSession(selected)"
        >
          {{
            s.taskNeedsMyAction(selected) ? '回到待办节点处理' : '回到会话继续'
          }}
        </button>
        <button
          v-if="s.taskNeedsOthersCollab(selected)"
          type="button"
          class="collab"
          @click="s.startCollabForTask(selected.id)"
        >
          发起事项协同
        </button>
        <p v-if="s.taskNeedsMyAction(selected)" class="act-hint">
          球在你这边 · 回会话定位到需确认/补充的节点继续处理
        </p>
        <p v-else-if="s.taskNeedsOthersCollab(selected)" class="act-hint">
          需其他人推进 · 可拉起 AI 主持的事项协同群
        </p>
      </aside>
      <aside v-else class="detail muted">
        <p>选中左侧任务查看进度、审批节点与账本单号。</p>
      </aside>
    </div>
  </section>
</template>

<style scoped>
.observe {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: #f7f9f8;
}

.obs-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 20px 10px;
  border-bottom: 1px solid rgba(55, 75, 80, 0.1);
  background: rgba(255, 255, 255, 0.9);
  flex-wrap: wrap;
}

.obs-head h2 {
  margin: 0;
  font-size: 16px;
  color: #1a2228;
  font-weight: 650;
}

.meta {
  margin: 4px 0 0;
  font-size: 12px;
  color: #4a5560;
}

.scopes {
  display: flex;
  gap: 6px;
}

.scopes button,
.filters button,
.date-bar button,
.drill-bar button {
  padding: 6px 10px;
  border-radius: 8px;
  font-size: 12px;
  color: #3d4a54;
  border: 1px solid transparent;
  background: rgba(255, 255, 255, 0.7);
}

.scopes button.on,
.filters button.on,
.date-bar button.on {
  background: rgba(45, 154, 127, 0.16);
  border-color: rgba(45, 154, 127, 0.35);
  color: #1a5c4c;
  font-weight: 650;
}

.drill-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding: 8px 20px;
  border-bottom: 1px solid rgba(55, 75, 80, 0.08);
  background: rgba(45, 154, 127, 0.06);
}

.drill-bar .up {
  font-weight: 650;
  color: #1a5c4c;
}

.drill-bar .hint {
  font-size: 11px;
  color: #5a6670;
}

.date-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding: 8px 20px;
  border-bottom: 1px solid rgba(55, 75, 80, 0.08);
  background: rgba(255, 255, 255, 0.55);
}

.date-label {
  font-size: 11px;
  color: #5a6670;
  margin-right: 4px;
}

.custom-range {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-left: 4px;
}

.custom-range input {
  padding: 4px 6px;
  border-radius: 6px;
  border: 1px solid rgba(55, 75, 80, 0.2);
  font-size: 12px;
  color: #2f3d48;
  background: #fff;
}

.custom-range span {
  color: #7a868f;
  font-size: 12px;
}

.filters {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 10px 20px;
  border-bottom: 1px solid rgba(55, 75, 80, 0.08);
  align-items: center;
}

.search {
  position: relative;
  flex: 1 1 220px;
  min-width: 180px;
  max-width: 320px;
  display: flex;
  align-items: center;
}

.search input {
  width: 100%;
  box-sizing: border-box;
  padding: 7px 32px 7px 12px;
  border-radius: 999px;
  border: 1px solid rgba(55, 75, 80, 0.16);
  background: #fff;
  font-size: 13px;
  color: #1c2430;
  outline: none;
}

.search input:focus {
  border-color: rgba(45, 154, 127, 0.45);
  box-shadow: 0 0 0 3px rgba(45, 154, 127, 0.12);
}

.search .sr {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
}

.clear-q {
  position: absolute;
  right: 6px;
  border: none;
  background: transparent;
  color: #8a949c;
  font-size: 16px;
  line-height: 1;
  padding: 4px 6px;
  cursor: pointer;
}

.split {
  flex: 1;
  min-height: 0;
  display: flex;
  gap: 0;
}

.list {
  flex: 1.2;
  min-width: 0;
  overflow: auto;
  padding: 10px 12px 16px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.row {
  text-align: left;
  padding: 10px 12px;
  border-radius: 10px;
  background: #fff;
  border: 1px solid rgba(55, 75, 80, 0.1);
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.row.on,
.row:hover {
  border-color: rgba(45, 154, 127, 0.4);
  box-shadow: 0 4px 14px rgba(40, 60, 70, 0.06);
}

.row-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.title {
  font-size: 13px;
  font-weight: 650;
  color: #1a2228;
}

.row-sub {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: #5a6670;
}

.row-ap {
  font-size: 11px;
  color: #b07020;
}

.row-ref {
  font-size: 11px;
  color: #2a7a66;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}

.badge {
  flex: none;
  padding: 2px 7px;
  border-radius: 6px;
  font-size: 10px;
  font-weight: 650;
}

.st-running {
  background: rgba(91, 141, 239, 0.16);
  color: #2a4f9e;
}
.st-waiting_user {
  background: rgba(201, 162, 39, 0.18);
  color: #7a5a10;
}
.st-waiting_approval {
  background: rgba(224, 122, 95, 0.18);
  color: #9a3d28;
}
.st-done {
  background: rgba(45, 154, 127, 0.16);
  color: #1a5c4c;
}
.st-failed {
  background: rgba(226, 85, 85, 0.14);
  color: #a03030;
}
.st-cancelled {
  background: rgba(90, 100, 110, 0.12);
  color: #5a6670;
}

.empty {
  margin: 24px;
  text-align: center;
  color: #5a6670;
  font-size: 13px;
}

.detail {
  width: min(320px, 38%);
  flex: none;
  border-left: 1px solid rgba(55, 75, 80, 0.1);
  padding: 16px 18px;
  background: rgba(255, 255, 255, 0.85);
  overflow: auto;
}

.detail.muted {
  display: flex;
  align-items: center;
  color: #5a6670;
  font-size: 13px;
}

.detail h3 {
  margin: 0 0 8px;
  font-size: 15px;
  color: #1a2228;
}

.ev {
  margin: 0 0 12px;
  font-size: 12.5px;
  line-height: 1.5;
  color: #2f3d48;
}

dl {
  margin: 0 0 16px;
  display: grid;
  grid-template-columns: 64px 1fr;
  gap: 8px 10px;
  font-size: 12.5px;
}

dt {
  color: #5a6670;
}

dd {
  margin: 0;
  color: #1a2228;
}

.refs {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  color: #2a7a66;
  font-size: 12px;
}

.resume {
  width: 100%;
  padding: 10px 12px;
  border-radius: 8px;
  background: #1a2228;
  color: #fff;
  font-size: 13px;
  font-weight: 600;
}

.collab {
  width: 100%;
  margin-top: 8px;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid rgba(45, 154, 127, 0.4);
  background: rgba(45, 154, 127, 0.12);
  color: #1a5c4c;
  font-size: 13px;
  font-weight: 650;
  cursor: pointer;
}

.act-hint {
  margin: 8px 0 0;
  font-size: 11px;
  color: #6a757e;
  line-height: 1.4;
}
</style>
