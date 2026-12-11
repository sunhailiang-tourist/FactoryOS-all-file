<script setup lang="ts">
/**
 * IM 治理 · 事件档案
 * 列表一眼类型/状态/卡点 → 详情：摘要 → 办结归因 → 过程节奏 → 奖罚流水
 */
import { computed } from 'vue'
import { v2Store as s } from '../mock/store'
import { imStore as im } from '../mock/im'
import type { MatterCaseStatus, MatterCaseType } from '../mock/im/types'

const statusChips: (MatterCaseStatus | '全部')[] = ['全部', '超时异常', '进行中', '已办结']
const typeChips: (MatterCaseType | '全部')[] = [
  '全部',
  '审批卡点',
  '产线异常',
  '出库协同',
  '退货异常',
  '汇报质疑',
  '直查直追',
  '事项协同',
]

const detail = computed(() => im.selectedMatterCase.value)
const actions = computed(() => im.selectedMatterActions.value)
const journey = computed(() => im.selectedMatterJourney.value)

/** 过程节奏：用动作流水做节点，去掉墙式 processBrief */
const rhythmSteps = computed(() =>
  actions.value.map((a, i) => ({
    id: a.id,
    action: a.action,
    actor: a.actorName,
    result: a.result,
    ts: a.ts,
    abnormal: !!a.abnormal,
    done: i < actions.value.length - 1 || detail.value?.status === '已办结',
  })),
)

function statusClass(s: MatterCaseStatus) {
  if (s === '超时异常') return 'st-abn'
  if (s === '已办结') return 'st-ok'
  return 'st-run'
}

/** 办结归因文案：人工必须带操作人 */
const settleBanner = computed(() => {
  const d = detail.value
  const j = journey.value
  if (!d) return null
  if (d.abnormal || j?.level === 'abnormal') {
    const acts = actions.value
    const miss = [...acts].reverse().find((a) => a.action === '超时异常' && a.actorId !== 'system')
    const scene = [...acts].reverse().find((a) => a.action === '现场异常')
    const up = [...acts].reverse().find((a) => a.action === 'Andon升级')
    if (scene) {
      return {
        kind: 'abn' as const,
        title: '现场异常',
        sub: `${scene.actorName} 带证确认 · ${scene.result} · 已入行政存档`,
      }
    }
    if (miss) {
      return {
        kind: 'abn' as const,
        title: '个人超时未接',
        sub: `${miss.actorName} · ${miss.result} · 主卡可再转派 · 可补超时未接理由`,
      }
    }
    if (up) {
      return {
        kind: 'abn' as const,
        title: '未认领升级',
        sub: `${up.result} · 协同警告可见 · 步骤仍可继续`,
      }
    }
    const sysTimeout = [...acts]
      .reverse()
      .find((a) => a.action === '超时异常' && (a.actorId === 'system' || /未定责/.test(a.result)))
    if (sysTimeout && (d.caseType === '直查直追' || /未定责|追责|直查/.test(d.matterTitle))) {
      return {
        kind: 'abn' as const,
        title: '未定责超时警告',
        sub: `${sysTimeout.result} · 步骤仍可继续`,
      }
    }
    return {
      kind: 'abn' as const,
      title: '行政异常',
      sub: '过程已入行政存档（统计/奖罚依据）· 步骤仍可继续',
    }
  }
  if (d.status !== '已办结' && !j?.closedAt) {
    return { kind: 'run' as const, title: '进行中', sub: '尚未办结落档' }
  }
  const mode = d.settleMode ?? j?.settleMode
  const who = d.settledByName ?? j?.settledByName
  if (mode === 'manual') {
    return {
      kind: 'manual' as const,
      title: '人工办结',
      sub: who ? `操作人：${who}` : '操作人未记录',
    }
  }
  return {
    kind: 'auto' as const,
    title: '自动办结',
    sub: who ? `由 ${who} 清算` : '由 Buddy AI / 系统清算',
  }
})

const dissolveLine = computed(() => {
  const d = detail.value
  if (!d || d.status !== '已办结') return ''
  const mode = d.dissolveMode
  const who = d.dissolvedByName
  if (mode === 'manual') return who ? `解散：人工 · ${who}` : '解散：人工'
  if (mode === 'auto') return '解散：自动 · 冷静期到期'
  return d.convTitle ? `通道：${d.convTitle}` : ''
})

const sim = computed(() => im.adminEventSim.value)

/** S6 · 本事项节点 SLA 触达（客管一眼） */
const slaTouchCount = computed(() =>
  detail.value ? im.countSlaTouches(detail.value.matterId) : 0,
)

function openThisGroup() {
  const id = sim.value.convId
  if (!id) return
  s.mainPane.value = 'im'
  im.selectConv(id)
  s.closeAdmin()
}

function runReassignTimeout() {
  im.simulateReassignTimeout()
}
</script>

<template>
  <section class="matter-arch">
    <header class="ma-head">
      <div>
        <h4 class="subh">事件档案</h4>
        <p class="ma-lead">
          以事项为中心 · 办结/超时后<strong>行程自动落档</strong> · 列表看类型/状态/卡点 ·
          点进看节奏与奖罚
        </p>
      </div>
      <div class="ma-stats" aria-label="事件统计">
        <span><b>{{ im.matterCaseStats.value.open }}</b> 进行中</span>
        <span class="abn"><b>{{ im.matterCaseStats.value.abnormal }}</b> 异常</span>
        <span class="ok"><b>{{ im.matterCaseStats.value.closed }}</b> 已办结</span>
      </div>
    </header>

    <!-- 详情 -->
    <div v-if="detail" class="ma-detail">
      <button type="button" class="back-btn" @click="im.closeMatterCase()">
        <span class="back-ico" aria-hidden="true">←</span>
        返回事件列表
      </button>

      <!-- ① 抬头 -->
      <header class="dt-hero">
        <div class="dt-top">
          <span class="pill type">{{ detail.caseType }}</span>
          <span class="pill" :class="statusClass(detail.status)">{{ detail.status }}</span>
          <span class="pill mute">{{ detail.jobPackLabel }}</span>
        </div>
        <h5 class="dt-title">{{ detail.matterTitle }}</h5>
        <p class="dt-id">
          <template v-if="detail.workRecordTitle && detail.workRecordTitle !== detail.matterTitle">
            工作记录 {{ detail.workRecordTitle }} ·
          </template>
          事项号 {{ detail.matterId }}
        </p>
        <p v-if="slaTouchCount > 0" class="dt-sla">
          节点 SLA 触达 {{ slaTouchCount }} 条（自动提醒 / 提示建群 / 短信 / 语音）· 过程见下方节奏
        </p>
      </header>

      <section class="sim-card" aria-label="本事件模拟">
        <h5 class="sec-h">本事件模拟</h5>
        <p class="sim-line">
          <b>{{ sim.matterTitle }}</b>
          · {{ sim.problem || '—' }}
        </p>
        <p class="sim-line">节点 {{ sim.node }} · 通道 {{ sim.convTitle || '未绑定群' }}</p>
        <div class="sim-actions">
          <button
            type="button"
            class="primary sm"
            :disabled="!sim.escalate.ok"
            @click="im.simulateAndonEscalate()"
          >
            模拟未认领超时升级
          </button>
          <p class="sim-hint">{{ sim.escalate.hint }}</p>
          <button
            type="button"
            class="primary sm"
            :disabled="!sim.reassignTimeout.ok"
            @click="runReassignTimeout"
          >
            模拟转派接应超时
          </button>
          <p class="sim-hint">{{ sim.reassignTimeout.hint }}</p>
          <button
            type="button"
            class="primary sm"
            :disabled="!sim.traceTimeout.ok"
            @click="im.simulateTraceTimeout()"
          >
            模拟未定责超时
          </button>
          <p class="sim-hint">{{ sim.traceTimeout.hint }}</p>
          <button
            type="button"
            class="primary sm"
            :disabled="!sim.dissolveDue.ok"
            @click="im.simulateDissolveDue()"
          >
            模拟冷静期到期
          </button>
          <p class="sim-hint">{{ sim.dissolveDue.hint }}</p>
          <button
            type="button"
            class="ghost-sm"
            :disabled="!sim.convId"
            @click="openThisGroup"
          >
            打开本事件协同群
          </button>
        </div>
      </section>

      <!-- ② 办结归因（人工必显操作人） -->
      <div v-if="settleBanner" class="settle-banner" :class="settleBanner.kind">
        <div class="sb-main">
          <strong>{{ settleBanner.title }}</strong>
          <span>{{ settleBanner.sub }}</span>
        </div>
        <p v-if="dissolveLine" class="sb-diss">{{ dissolveLine }}</p>
      </div>

      <!-- ③ 一眼摘要（不重复过程墙） -->
      <section class="sum-card" aria-label="事件摘要">
        <div class="sum-row">
          <div class="sum-cell">
            <span class="k">问题</span>
            <p>{{ detail.problem || '—' }}</p>
          </div>
          <div class="sum-cell">
            <span class="k">结论</span>
            <p>{{ detail.conclusion || '—' }}</p>
          </div>
        </div>
        <div class="sum-meta">
          <div>
            <span class="k">卡点</span>
            <div class="tags">
              <i v-for="t in detail.bottleneckTags" :key="t" class="tag">{{ t }}</i>
              <span v-if="!detail.bottleneckTags.length" class="muted">{{ detail.bottleneck }}</span>
            </div>
          </div>
          <div>
            <span class="k">涉事人</span>
            <p class="meta-p">{{ detail.stakeholders.join('、') || '—' }}</p>
          </div>
          <div>
            <span class="k">时间</span>
            <p class="meta-p">
              {{ im.formatCaseTime(detail.startedAt) }}
              <template v-if="detail.closedAt">
                → {{ im.formatCaseTime(detail.closedAt) }}
              </template>
            </p>
          </div>
          <div v-if="detail.originLocator">
            <span class="k">真相定位</span>
            <p class="meta-p">{{ detail.originLocator }}</p>
          </div>
          <div v-if="detail.convTitle && detail.convTitle !== detail.matterTitle">
            <span class="k">通道</span>
            <p class="meta-p">
              {{ detail.convTitle }}
              <em v-if="detail.status === '已办结'">已解散</em>
              <em v-else-if="detail.status === '超时异常'">⚠ 卡点警告</em>
            </p>
          </div>
        </div>
      </section>

      <!-- ④ 过程节奏 -->
      <section class="rhythm" aria-label="过程节奏">
        <h5 class="sec-h">过程节奏</h5>
        <ol v-if="rhythmSteps.length" class="r-list">
          <li
            v-for="(s, i) in rhythmSteps"
            :key="s.id"
            :class="{ done: s.done, abn: s.abnormal, last: i === rhythmSteps.length - 1 }"
          >
            <span class="r-dot" aria-hidden="true">{{ s.done ? '✓' : i + 1 }}</span>
            <div class="r-body">
              <div class="r-top">
                <strong>{{ s.action }}</strong>
                <time>{{ im.formatCaseTime(s.ts) }}</time>
              </div>
              <p class="r-who">{{ s.actor }}</p>
              <p class="r-res">{{ s.result }}</p>
            </div>
          </li>
        </ol>
        <p v-else class="empty">暂无过程节点</p>
      </section>

      <p v-if="detail.evidenceRef" class="ev-foot">证据 {{ detail.evidenceRef }}</p>
    </div>

    <!-- 列表 -->
    <div v-else class="ma-list-wrap">
      <div class="ma-tools">
        <input
          v-model="im.matterCaseQuery.value"
          type="search"
          class="ma-search"
          placeholder="搜事项 / 卡点 / 人名 / 单号…"
        />
        <div class="chips" role="tablist" aria-label="按状态">
          <button
            v-for="s in statusChips"
            :key="s"
            type="button"
            :class="{ on: im.matterCaseStatusFilter.value === s }"
            @click="im.setMatterCaseStatusFilter(s)"
          >
            {{ s }}
          </button>
        </div>
        <div class="chips types" role="tablist" aria-label="按类型">
          <button
            v-for="t in typeChips"
            :key="t"
            type="button"
            :class="{ on: im.matterCaseTypeFilter.value === t }"
            @click="im.setMatterCaseTypeFilter(t)"
          >
            {{ t }}
          </button>
        </div>
      </div>

      <div class="ma-table" role="table">
        <div class="ma-thead" role="row">
          <span>类型</span>
          <span>状态</span>
          <span>协同群</span>
          <span>卡点</span>
          <span>域</span>
          <span>更新</span>
        </div>
        <button
          v-for="c in im.filteredMatterCases.value"
          :key="c.matterId"
          type="button"
          class="ma-row"
          :class="{ abn: c.abnormal }"
          role="row"
          @click="im.openMatterCase(c.matterId)"
        >
          <span class="cell type">{{ c.caseType }}</span>
          <span class="cell">
            <i class="st" :class="statusClass(c.status)">{{ c.status }}</i>
          </span>
          <span class="cell title">
            <strong>{{ c.matterTitle }}</strong>
            <em>
              <template v-if="c.workRecordTitle && c.workRecordTitle !== c.matterTitle">
                {{ c.workRecordTitle }} ·
              </template>
              {{ c.stakeholders.slice(0, 3).join('、') }}
              <template v-if="c.settleMode === 'manual' && c.settledByName">
                · 人工 {{ c.settledByName }}
              </template>
              <template v-else-if="c.status === '已办结'"> · 行程已落档</template>
              <template v-else-if="c.status === '超时异常'"> · ⚠ 超时异常</template>
            </em>
          </span>
          <span class="cell bn">
            <template v-if="c.bottleneckTags.length">
              <i v-for="t in c.bottleneckTags.slice(0, 2)" :key="t" class="tag">{{ t }}</i>
            </template>
            <template v-else>{{ c.bottleneck }}</template>
          </span>
          <span class="cell mute">{{ c.jobPackLabel }}</span>
          <span class="cell mute">{{ im.formatCaseTime(c.updatedAt) }}</span>
        </button>
        <p v-if="!im.filteredMatterCases.value.length" class="empty">无匹配事件</p>
      </div>
    </div>
  </section>
</template>

<style scoped>
.matter-arch {
  margin-top: 4px;
}

.ma-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
}

.subh {
  margin: 18px 0 4px;
  font-size: 13px;
  color: #1a2228;
}

.ma-lead {
  margin: 0;
  font-size: 12px;
  color: #5a6670;
  line-height: 1.4;
}

.ma-stats {
  display: flex;
  gap: 12px;
  font-size: 12px;
  color: #4a5560;
  padding-top: 16px;
}

.ma-stats b {
  font-size: 15px;
  color: #1a2228;
  margin-right: 2px;
}

.ma-stats .abn b {
  color: #a03a1a;
}

.ma-stats .ok b {
  color: #1a6b56;
}

.ma-detail {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.back-btn {
  align-self: flex-start;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border-radius: 10px;
  border: 1px solid rgba(26, 107, 86, 0.35);
  background: #fff;
  color: #1a6b56;
  font-size: 13px;
  font-weight: 650;
  cursor: pointer;
  box-shadow: 0 1px 0 rgba(26, 107, 86, 0.08);
}

.back-btn:hover {
  background: #f3faf7;
}

.back-ico {
  display: inline-flex;
  width: 22px;
  height: 22px;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  background: rgba(26, 107, 86, 0.12);
  font-size: 13px;
}

.dt-hero {
  padding: 14px 16px;
  border-radius: 12px;
  background: #fff;
  border: 1px solid rgba(55, 75, 80, 0.12);
}

.dt-top {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 8px;
}

.pill {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 650;
}

.pill.type {
  background: rgba(26, 107, 86, 0.12);
  color: #1a6b56;
}

.pill.mute {
  background: rgba(55, 75, 80, 0.08);
  color: #5a6670;
  font-weight: 500;
}

.st-run {
  background: rgba(42, 122, 180, 0.12);
  color: #1a5a8a;
}

.st-ok {
  background: rgba(26, 143, 106, 0.14);
  color: #1a6b56;
}

.st-abn {
  background: rgba(196, 92, 38, 0.14);
  color: #a03a1a;
}

.dt-title {
  margin: 0;
  font-size: 17px;
  color: #1a2228;
  line-height: 1.3;
}

.dt-id {
  margin: 4px 0 0;
  font-size: 11px;
  color: #8a969c;
}

.dt-sla {
  margin: 8px 0 0;
  font-size: 12px;
  color: #1a6b56;
  line-height: 1.4;
}

.sim-card {
  padding: 14px 16px;
  border-radius: 12px;
  background: #f7fbf9;
  border: 1px solid rgba(26, 107, 86, 0.22);
}

.sim-line {
  margin: 0 0 6px;
  font-size: 13px;
  color: #2f3d48;
  line-height: 1.45;
}

.sim-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  margin-top: 10px;
}

.sim-actions .primary.sm {
  padding: 6px 12px;
  border-radius: 8px;
  border: none;
  background: #1a2228;
  color: #fff;
  font-size: 12px;
  font-weight: 600;
}

.sim-actions .primary.sm:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.sim-hint {
  margin: 0 0 8px;
  font-size: 11.5px;
  color: #5a6670;
  line-height: 1.4;
}

.ghost-sm {
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid rgba(55, 75, 80, 0.2);
  background: #fff;
  color: #2f3d48;
  font-size: 12px;
}

.ghost-sm:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.settle-banner {
  padding: 12px 14px;
  border-radius: 12px;
  border: 1px solid transparent;
}

.settle-banner.auto {
  background: #f3faf7;
  border-color: rgba(26, 143, 106, 0.28);
}

.settle-banner.manual {
  background: #fff8f0;
  border-color: rgba(196, 120, 38, 0.4);
}

.settle-banner.abn {
  background: #fff5f2;
  border-color: rgba(196, 92, 38, 0.4);
}

.settle-banner.run {
  background: #f4f7f8;
  border-color: rgba(55, 75, 80, 0.12);
}

.sb-main {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 10px;
}

.sb-main strong {
  font-size: 15px;
  color: #1a2228;
}

.settle-banner.manual .sb-main strong {
  color: #a05a12;
}

.settle-banner.auto .sb-main strong {
  color: #1a6b56;
}

.settle-banner.abn .sb-main strong {
  color: #a03a1a;
}

.sb-main span {
  font-size: 13px;
  font-weight: 650;
  color: #2f3d48;
}

.sb-diss {
  margin: 6px 0 0;
  font-size: 12px;
  color: #6a7880;
}

.sum-card {
  padding: 14px 16px;
  border-radius: 12px;
  background: #fff;
  border: 1px solid rgba(55, 75, 80, 0.12);
}

.sum-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  margin-bottom: 14px;
  padding-bottom: 14px;
  border-bottom: 1px solid rgba(55, 75, 80, 0.08);
}

.sum-cell .k,
.sum-meta .k {
  display: block;
  font-size: 11px;
  color: #8a969c;
  margin-bottom: 4px;
}

.sum-cell p {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: #1a2228;
  line-height: 1.4;
}

.sum-meta {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px 16px;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.tag {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 4px;
  background: rgba(55, 75, 80, 0.08);
  font-style: normal;
  font-size: 11px;
  color: #3a4a50;
}

.meta-p {
  margin: 0;
  font-size: 13px;
  color: #1a2228;
  line-height: 1.4;
}

.meta-p em {
  margin-left: 6px;
  font-style: normal;
  font-size: 11px;
  color: #8a969c;
}

.muted {
  font-size: 13px;
  color: #8a969c;
}

.rhythm {
  padding: 14px 16px 8px;
  border-radius: 12px;
  background: #fff;
  border: 1px solid rgba(55, 75, 80, 0.12);
}

.sec-h {
  margin: 0 0 12px;
  font-size: 13px;
  color: #1a2228;
}

.r-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.r-list li {
  display: grid;
  grid-template-columns: 28px 1fr;
  gap: 10px;
  position: relative;
  padding-bottom: 14px;
}

.r-list li:not(.last)::before {
  content: '';
  position: absolute;
  left: 13px;
  top: 28px;
  bottom: 0;
  width: 2px;
  background: rgba(55, 75, 80, 0.12);
}

.r-list li.done:not(.last)::before {
  background: rgba(26, 143, 106, 0.35);
}

.r-dot {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 700;
  background: #eef1f2;
  color: #5a6670;
  z-index: 1;
}

.r-list li.done .r-dot {
  background: #1a8f6a;
  color: #fff;
}

.r-list li.abn .r-dot {
  background: #c45c26;
  color: #fff;
}

.r-top {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  align-items: baseline;
}

.r-top strong {
  font-size: 13px;
  color: #1a2228;
}

.r-top time {
  font-size: 11px;
  color: #8a969c;
  flex: none;
}

.r-who {
  margin: 2px 0 0;
  font-size: 12px;
  color: #5a6670;
}

.r-res {
  margin: 4px 0 0;
  font-size: 12.5px;
  color: #2f3d48;
  line-height: 1.4;
}

.ev-foot {
  margin: 0;
  font-size: 12px;
  color: #1a6b56;
}

.empty {
  margin: 0;
  padding: 12px 0;
  text-align: center;
  font-size: 13px;
  color: #8a969c;
}

.ma-tools {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 10px;
}

.ma-search {
  width: 100%;
  box-sizing: border-box;
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid rgba(55, 75, 80, 0.16);
  background: #fff;
  font-size: 13px;
  font-family: inherit;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.chips button {
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid rgba(55, 75, 80, 0.14);
  background: #fff;
  font-size: 12px;
  color: #2f3d48;
  cursor: pointer;
}

.chips button.on {
  background: #1a2228;
  border-color: #1a2228;
  color: #fff;
  font-weight: 600;
}

.chips.types button.on {
  background: #1a6b56;
  border-color: #1a6b56;
}

.ma-table {
  display: flex;
  flex-direction: column;
  border: 1px solid rgba(55, 75, 80, 0.12);
  border-radius: 10px;
  overflow: hidden;
  background: #fff;
}

.ma-thead,
.ma-row {
  display: grid;
  grid-template-columns: 72px 72px minmax(0, 1.4fr) minmax(0, 1fr) 40px 72px;
  gap: 8px;
  align-items: center;
  padding: 10px 12px;
  text-align: left;
}

.ma-thead {
  background: #f0f3f4;
  font-size: 11px;
  font-weight: 650;
  color: #5a6670;
}

.ma-row {
  border: 0;
  border-top: 1px solid rgba(55, 75, 80, 0.08);
  background: #fff;
  cursor: pointer;
  font: inherit;
  color: inherit;
}

.ma-row:hover {
  background: #f7fbf9;
}

.ma-row.abn {
  background: #fff8f4;
}

.cell {
  font-size: 12.5px;
  color: #1a2228;
  min-width: 0;
}

.cell.type {
  font-weight: 650;
  font-size: 12px;
  color: #1a5c4c;
}

.cell.title {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.cell.title strong {
  font-size: 13px;
  font-weight: 650;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.cell.title em {
  font-style: normal;
  font-size: 11px;
  color: #6a7880;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.cell.bn {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  font-size: 11px;
  color: #6a7880;
}

.cell.mute {
  font-size: 11px;
  color: #8a969c;
}

.st {
  display: inline-block;
  padding: 2px 6px;
  border-radius: 4px;
  font-style: normal;
  font-size: 11px;
  font-weight: 650;
}

@media (max-width: 720px) {
  .sum-row,
  .sum-meta {
    grid-template-columns: 1fr;
  }
  .ma-thead {
    display: none;
  }
  .ma-row {
    grid-template-columns: 1fr auto;
  }
  .ma-row .cell.title {
    grid-column: 1 / -1;
  }
  .ma-row .cell.bn {
    grid-column: 1 / -1;
  }
  .ma-row .cell.mute {
    display: none;
  }
}
</style>
