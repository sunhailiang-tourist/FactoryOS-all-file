<script setup lang="ts">
/**
 * 手机 · 工作观测 — 紧凑筛选坞 + 列表；日期/状态与 PC 同源
 */
import { computed, ref } from 'vue'
import { v2Store as s } from '../mock/store'
import { TASK_STATUS_LABEL } from '../mock/tasks'
import type { DateRangePreset, ObserveScope, TaskInstance, TaskStatus } from '../mock/types'

const DATE_PRESETS: { id: DateRangePreset; label: string; short: string }[] = [
  { id: 'today', label: '今日', short: '今日' },
  { id: '7d', label: '近 7 天', short: '7天' },
  { id: '30d', label: '近 30 天', short: '30天' },
  { id: 'all', label: '全部历史', short: '全部' },
  { id: 'custom', label: '自定义', short: '自定义' },
]

const SCOPE_LABEL: Record<ObserveScope, string> = {
  self: '与我相关',
  dept: '本部门',
  company: '公司',
}

const statusOpen = ref(false)

const rows = computed(() => s.filteredVisibleTasks.value)

const selected = computed(
  () => s.tasks.value.find((t) => t.id === s.selectedTaskId.value) ?? null,
)

const multiScope = computed(() => s.allowedScopes.value.length > 1)

const statusLabel = computed(() =>
  s.statusFilter.value === 'all' ? '全部状态' : TASK_STATUS_LABEL[s.statusFilter.value],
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

function pickStatus(st: TaskStatus | 'all') {
  s.setStatusFilter(st)
  if (st !== 'all') statusOpen.value = false
}

function pick(t: TaskInstance) {
  s.selectedTaskId.value = t.id
}

function resume(t: TaskInstance) {
  s.resumeTaskSession(t)
}

function fmtTime(ts: number) {
  const d = new Date(ts)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}
</script>

<template>
  <section class="m-obs">
    <header class="nav">
      <h1>工作记录</h1>
      <p class="meta">
        <span v-if="!multiScope" class="tag">{{ SCOPE_LABEL[s.observeScope.value] }}</span>
        待处理 {{ s.blockedCount.value }} · {{ rows.length }} 条
        <template v-if="s.drillPathLabel.value"> · {{ s.drillPathLabel.value }}</template>
      </p>
    </header>

    <div v-if="!s.canSeeObserve.value" class="deny">
      <p>当前组织角色看不到工作记录。</p>
      <button type="button" @click="s.setMobileTab('chat')">回助理跟进</button>
    </div>

    <template v-else>
      <div class="dock">
        <!-- 多视野才出分段；单视野已在标题显示 -->
        <div v-if="multiScope" class="seg">
          <button
            v-for="scope in s.allowedScopes.value"
            :key="scope"
            type="button"
            :class="{ on: s.observeScope.value === scope }"
            @click="s.setObserveScope(scope)"
          >
            {{ SCOPE_LABEL[scope] }}
          </button>
        </div>

        <!-- 日期：单行横滑，主操作 -->
        <div class="rail">
          <span class="rail-ico" aria-hidden="true">日</span>
          <div class="rail-track">
            <button
              v-for="p in DATE_PRESETS"
              :key="p.id"
              type="button"
              class="chip"
              :class="{ on: s.dateRange.value === p.id }"
              :title="p.label"
              @click="pickRange(p.id)"
            >
              {{ p.short }}
            </button>
          </div>
        </div>

        <div v-if="s.dateRange.value === 'custom'" class="custom">
          <input v-model="s.customFrom.value" type="date" @change="onCustomChange" />
          <i>—</i>
          <input v-model="s.customTo.value" type="date" @change="onCustomChange" />
        </div>

        <!-- 状态：默认一行摘要，点开再选 -->
        <div class="status-row">
          <button type="button" class="status-btn" @click="statusOpen = !statusOpen">
            <span class="k">状态</span>
            <strong>{{ statusLabel }}</strong>
            <em :class="{ open: statusOpen }">▾</em>
          </button>
          <button
            v-if="s.statusFilter.value !== 'all'"
            type="button"
            class="clear"
            @click="pickStatus('all')"
          >
            清除
          </button>
        </div>

        <label class="search">
          <input
            v-model="s.taskSearchQuery.value"
            type="search"
            placeholder="检索标题 / 单号 / 人…"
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

        <div v-if="statusOpen" class="rail sub">
          <div class="rail-track">
            <button
              type="button"
              class="chip"
              :class="{ on: s.statusFilter.value === 'all' }"
              @click="pickStatus('all')"
            >
              全部
            </button>
            <button
              v-for="(label, key) in TASK_STATUS_LABEL"
              :key="key"
              type="button"
              class="chip"
              :class="{ on: s.statusFilter.value === key }"
              @click="pickStatus(key as TaskStatus)"
            >
              {{ label }}
            </button>
          </div>
        </div>

        <div v-if="s.canDrillDown.value && (showCompanyDrill || s.drillPerson.value || s.drillDept.value)" class="rail sub">
          <span class="rail-ico soft">钻</span>
          <div class="rail-track">
            <button
              v-if="s.drillPerson.value || (s.isCompanyObserver.value && s.drillDept.value)"
              type="button"
              class="chip ghost"
              @click="s.drillUp()"
            >
              ← 上一级
            </button>
            <template v-if="showCompanyDrill">
              <button
                v-for="chip in drillChips"
                :key="chip"
                type="button"
                class="chip ghost"
                @click="drillChipMode === 'dept' ? s.drillToDept(chip) : s.drillToPerson(chip)"
              >
                {{ chip }}
              </button>
            </template>
          </div>
        </div>
      </div>

      <ul class="list">
        <li
          v-for="t in rows"
          :key="t.id"
          :class="{ on: t.id === s.selectedTaskId.value }"
          @click="pick(t)"
        >
          <div class="row-main">
            <strong>{{ t.title }}</strong>
            <span class="st" :class="'st-' + t.status">{{ TASK_STATUS_LABEL[t.status] }}</span>
          </div>
          <em>{{ t.initiator }} · {{ t.dept }} · {{ fmtTime(t.updatedAt) }}</em>
        </li>
      </ul>
      <p v-if="!rows.length" class="empty">
        {{
          s.taskSearchQuery.value.trim()
            ? '没有匹配的工作记录'
            : '当前日期与状态下无任务'
        }}
      </p>

      <aside v-if="selected" class="detail">
        <h3>{{ selected.title }}</h3>
        <p class="dmeta">
          {{ TASK_STATUS_LABEL[selected.status] }} · {{ selected.initiator }} · {{ selected.dept }}
        </p>
        <p v-if="selected.approval" class="refs">
          卡点：{{ selected.approval.who }} · {{ selected.approval.rule }}
        </p>
        <p v-if="selected.resultRefs?.length" class="refs">
          账本：{{ selected.resultRefs.join(' · ') }}
        </p>
        <p v-else class="refs mute">尚无账本引用 · 结果会随 PC 执行同步到此</p>
        <button type="button" class="resume" @click="resume(selected)">
          {{
            s.taskNeedsMyAction(selected) ? '回到待办节点处理' : '回会话跟进'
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
          球在你这边 · 回会话定位节点继续处理
        </p>
        <p v-else-if="s.taskNeedsOthersCollab(selected)" class="act-hint">
          需其他人推进 · 可拉起事项协同
        </p>
      </aside>
    </template>
  </section>
</template>

<style scoped>
.m-obs {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: #eef1f0;
  overflow: hidden;
  font-family: inherit;
  color: #111;
}

.nav {
  padding: 6px 16px 8px;
  background: #fff;
  text-align: center;
  flex-shrink: 0;
}

.nav h1 {
  margin: 0;
  font-size: 17px;
  font-weight: 650;
  letter-spacing: -0.4px;
  line-height: 22px;
}

.meta {
  margin: 3px 0 0;
  font-size: 12px;
  line-height: 16px;
  color: rgba(60, 60, 67, 0.55);
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 4px;
  align-items: center;
}

.tag {
  display: inline-block;
  padding: 1px 7px;
  border-radius: 999px;
  background: rgba(45, 154, 127, 0.12);
  color: #1a7a60;
  font-size: 11px;
  font-weight: 600;
}

/* 筛选坞：一张卡片，少标签、多横滑 */
.dock {
  flex-shrink: 0;
  margin: 0 10px 8px;
  padding: 10px 10px 8px;
  border-radius: 14px;
  background: linear-gradient(165deg, #ffffff 0%, #f7faf9 100%);
  border: 1px solid rgba(45, 154, 127, 0.14);
  box-shadow: 0 6px 18px rgba(30, 50, 45, 0.06);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.seg {
  display: flex;
  padding: 2px;
  border-radius: 10px;
  background: rgba(28, 40, 36, 0.06);
}

.seg button {
  flex: 1;
  border: none;
  background: transparent;
  padding: 7px 4px;
  border-radius: 8px;
  font-size: 12px;
  font-weight: 500;
  color: rgba(20, 30, 28, 0.55);
  cursor: pointer;
}

.seg button.on {
  background: #fff;
  color: #0f1a16;
  font-weight: 650;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

.rail {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.rail.sub {
  padding-top: 2px;
}

.rail-ico {
  flex: 0 0 auto;
  width: 22px;
  height: 22px;
  border-radius: 6px;
  display: grid;
  place-items: center;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0;
  color: #fff;
  background: linear-gradient(145deg, #2d9a7f, #1f7a63);
}

.rail-ico.soft {
  background: rgba(45, 154, 127, 0.16);
  color: #1a7a60;
}

.rail-track {
  flex: 1;
  min-width: 0;
  display: flex;
  gap: 6px;
  overflow-x: auto;
  padding-bottom: 1px;
  -webkit-overflow-scrolling: touch;
  scrollbar-width: none;
}

.rail-track::-webkit-scrollbar {
  display: none;
}

.chip {
  flex: 0 0 auto;
  border: 1px solid transparent;
  background: rgba(28, 40, 36, 0.05);
  color: #1a2220;
  padding: 6px 11px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 500;
  line-height: 16px;
  cursor: pointer;
  white-space: nowrap;
}

.chip.on {
  background: #1a2220;
  color: #fff;
  border-color: #1a2220;
}

.chip.ghost {
  background: rgba(45, 154, 127, 0.1);
  color: #1a7a60;
  border-color: rgba(45, 154, 127, 0.2);
}

.custom {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: 6px;
  padding: 2px 0 0 30px;
}

.custom i {
  font-style: normal;
  color: rgba(60, 60, 67, 0.4);
  font-size: 12px;
}

.custom input {
  width: 100%;
  min-width: 0;
  border: 1px solid rgba(45, 154, 127, 0.22);
  border-radius: 10px;
  padding: 7px 8px;
  font-size: 12px;
  background: #fff;
  color: #111;
  font-variant-numeric: tabular-nums;
}

.search {
  position: relative;
  display: block;
  margin: 0 0 8px;
}

.search input {
  width: 100%;
  box-sizing: border-box;
  padding: 10px 36px 10px 12px;
  border-radius: 12px;
  border: 1px solid rgba(0, 0, 0, 0.08);
  background: #fff;
  font-size: 15px;
  color: #111;
  outline: none;
}

.search input:focus {
  border-color: rgba(45, 154, 127, 0.4);
}

.clear-q {
  position: absolute;
  right: 8px;
  top: 50%;
  transform: translateY(-50%);
  border: none;
  background: transparent;
  color: #8a8a8a;
  font-size: 18px;
  padding: 4px 6px;
  cursor: pointer;
}

.status-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-left: 2px;
}

.status-btn {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  border: 1px solid rgba(28, 40, 36, 0.08);
  background: rgba(28, 40, 36, 0.03);
  border-radius: 10px;
  padding: 8px 10px;
  cursor: pointer;
  text-align: left;
}

.status-btn .k {
  font-size: 11px;
  font-weight: 600;
  color: rgba(60, 60, 67, 0.5);
}

.status-btn strong {
  flex: 1;
  font-size: 13px;
  font-weight: 600;
  color: #111;
}

.status-btn em {
  font-style: normal;
  font-size: 11px;
  color: rgba(60, 60, 67, 0.45);
  transition: transform 0.15s ease;
}

.status-btn em.open {
  transform: rotate(180deg);
}

.clear {
  flex: 0 0 auto;
  border: none;
  background: transparent;
  color: #2d9a7f;
  font-size: 12px;
  font-weight: 600;
  padding: 6px 4px;
  cursor: pointer;
}

.deny,
.empty {
  padding: 28px 20px;
  text-align: center;
  font-size: 15px;
  line-height: 20px;
  color: rgba(60, 60, 67, 0.6);
}

.deny button,
.resume {
  margin-top: 12px;
  min-height: 44px;
  padding: 0 18px;
  border-radius: 12px;
  border: none;
  background: #1a2220;
  color: #fff;
  font-size: 17px;
  font-weight: 600;
  cursor: pointer;
}

.collab {
  display: block;
  width: 100%;
  margin-top: 8px;
  min-height: 44px;
  padding: 0 18px;
  border-radius: 12px;
  border: 1px solid rgba(45, 154, 127, 0.45);
  background: rgba(45, 154, 127, 0.12);
  color: #1a5c4c;
  font-size: 16px;
  font-weight: 650;
  cursor: pointer;
}

.act-hint {
  margin: 8px 0 0;
  font-size: 12px;
  color: rgba(60, 60, 67, 0.6);
  line-height: 1.4;
}

.list {
  list-style: none;
  margin: 0;
  padding: 0;
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  background: #fff;
  border-radius: 12px 12px 0 0;
}

.list li {
  padding: 12px 16px;
  border-bottom: 0.5px solid rgba(60, 60, 67, 0.1);
  cursor: pointer;
}

.list li.on {
  background: rgba(45, 154, 127, 0.07);
}

.row-main {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
}

.row-main strong {
  font-size: 16px;
  font-weight: 500;
  letter-spacing: -0.3px;
  line-height: 21px;
  color: #111;
}

.st {
  flex: 0 0 auto;
  font-size: 11px;
  font-weight: 600;
  line-height: 13px;
  padding: 3px 7px;
  border-radius: 6px;
  background: rgba(45, 154, 127, 0.12);
  color: #1a7a60;
}

.st-waiting_approval,
.st-waiting_user,
.st-blocked,
.st-failed {
  background: rgba(255, 59, 48, 0.1);
  color: #d70015;
}

.list em {
  display: block;
  margin-top: 3px;
  font-style: normal;
  font-size: 12px;
  line-height: 16px;
  color: rgba(60, 60, 67, 0.55);
}

.detail {
  flex-shrink: 0;
  padding: 14px 16px 16px;
  background: #fff;
  border-top: 0.5px solid rgba(60, 60, 67, 0.12);
}

.detail h3 {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  line-height: 22px;
}

.dmeta {
  margin: 4px 0 0;
  font-size: 13px;
  line-height: 18px;
  color: rgba(60, 60, 67, 0.6);
}

.refs {
  margin: 8px 0 0;
  font-size: 15px;
  line-height: 20px;
  color: #111;
}

.refs.mute {
  color: rgba(60, 60, 67, 0.45);
}

.resume {
  width: 100%;
}
</style>
