<script setup lang="ts">
/**
 * S2 异常工单卡 — 聊天里唯一一张活现场单：按钮随状态变，点/悬停说明当前步。
 * 上游：AI 推动群 andon_card。下游：认领 / 转派 / 现场确认（行动另发操作人气泡）。
 */
import { computed } from 'vue'
import { imStore as im } from '../../mock/im'
import type { ImMessage } from '../../mock/im/types'

const props = defineProps<{
  msg: ImMessage
  compact?: boolean
}>()

const a = computed(() => props.msg.andon!)

const chip = computed(() => {
  const p = a.value.pendingOffer
  if (p?.status === 'pending') return { t: `待${p.toName}接应`, k: 'wait' }
  if (a.value.confirmedAt) return { t: '已确认', k: 'ok' }
  if (a.value.ownerName) return { t: a.value.ownerName, k: 'ok' }
  if (a.value.escalated) return { t: '已升级', k: 'up' }
  return { t: '待认领', k: 'wait' }
})

const canAct = computed(() => im.canAndonCardActions(im.activeConv.value, props.msg))

const pending = computed(() => a.value.pendingOffer?.status === 'pending')
const claimed = computed(() => !!a.value.ownerId)
const confirmed = computed(() => !!a.value.confirmedAt)

const claimHint = computed(() => {
  if (pending.value) return `转派待 ${a.value.pendingOffer?.toName} 接应，暂不能改认领`
  if (claimed.value) return `已由 ${a.value.ownerName} 认领`
  return '认领后可转派或现场确认'
})

const reassignHint = computed(() => {
  if (confirmed.value) return '现场已确认，无需再转派'
  if (pending.value) return `已指定 ${a.value.pendingOffer?.toName} · 等待对方接应`
  if (!claimed.value) return '未认领也可转派；对方确认后才转移责任'
  return '指定接应人 · 确认后才转移责任'
})

const confirmHint = computed(() => {
  if (confirmed.value) return a.value.confirmKind === 'scene_abnormal' ? '现场已确认（发现异常）' : '现场已确认（情况属实）'
  if (!claimed.value) return '请先认领异常卡'
  if (pending.value) return `转派待接应中，仍可由 ${a.value.ownerName} 做现场确认`
  return '记录现场结论'
})

const nextLine = computed(() => {
  if (confirmed.value)
    return '现场已核实 · 请到任务卡回写结案，群才会解散'
  if (pending.value) return `下一步：等 ${a.value.pendingOffer?.toName} 接受或拒绝`
  if (claimed.value) return '下一步：转派或现场确认'
  if (a.value.escalated) return '已超时升级 · 请先认领'
  return '下一步：认领本单'
})

function tapClaim() {
  if (pending.value || claimed.value) {
    im.showToast(claimHint.value)
    return
  }
  im.claimAndon()
}

function tapReassign() {
  if (confirmed.value || pending.value) {
    im.showToast(reassignHint.value)
    return
  }
  im.openAndonReassign()
}

function tapConfirm() {
  im.confirmAndonOnsite()
}
</script>

<template>
  <article class="ticket" :class="{ compact, claimed, confirmed, wait: pending }">
    <header class="hd">
      <span class="mark" aria-hidden="true">异</span>
      <div class="who">
        <p class="loc">{{ a.line }}</p>
      </div>
      <span class="chip" :class="chip.k">{{ chip.t }}</span>
    </header>
    <p class="issue">{{ a.defect }}</p>
    <div class="next">
      <span>建议动作</span>
      <p>{{ a.suggestedAction }}</p>
    </div>
    <div v-if="canAct" class="acts" @click.stop>
      <button
        type="button"
        class="btn"
        :class="claimed || pending ? 'done' : 'go'"
        :title="claimHint"
        :aria-label="claimHint"
        @click="tapClaim"
      >
        {{ claimed ? '已认领' : '认领' }}
      </button>
      <button
        type="button"
        class="btn"
        :class="pending || confirmed ? 'done' : claimed && !confirmed ? 'go-soft' : 'ghost'"
        :title="reassignHint"
        :aria-label="reassignHint"
        @click="tapReassign"
      >
        {{ pending ? '待接应' : '转派' }}
      </button>
      <button
        type="button"
        class="btn"
        :class="confirmed ? 'done' : claimed && !pending ? 'go' : 'ghost'"
        :title="confirmHint"
        :aria-label="confirmHint"
        @click="tapConfirm"
      >
        {{ confirmed ? '已确认' : '现场确认' }}
      </button>
    </div>
    <p v-if="a.superseded" class="now">本轮转派已作废留证 · 请使用主持新发的异常卡</p>
    <p v-else-if="canAct" class="now">{{ nextLine }}</p>
  </article>
</template>

<style scoped>
.ticket {
  width: 280px;
  max-width: 100%;
  overflow: hidden;
  border-radius: 12px;
  background: #fff;
  box-shadow:
    0 0 0 1px rgba(180, 72, 40, 0.12),
    0 6px 16px rgba(80, 40, 20, 0.06);
}

.ticket.compact {
  width: 100%;
  max-width: 280px;
  border-radius: 10px;
}

.hd {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 10px 0;
}

.mark {
  flex: none;
  width: 22px;
  height: 22px;
  border-radius: 7px;
  background: #c45c26;
  color: #fff;
  font-size: 11px;
  font-weight: 800;
  display: grid;
  place-items: center;
  letter-spacing: 0;
}

.who {
  flex: 1;
  min-width: 0;
}

.loc {
  margin: 0;
  font-size: 13px;
  font-weight: 700;
  color: #1a2228;
  line-height: 1.3;
}

.compact .loc {
  font-size: 14px;
}

.chip {
  flex: none;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 650;
  line-height: 1.4;
}

.chip.wait {
  background: #fff1e4;
  color: #b24716;
}

.chip.up {
  background: #fdecea;
  color: #9b1c1c;
}

.chip.ok {
  background: #e7f6f0;
  color: #1a5c4c;
}

.issue {
  margin: 8px 12px 0;
  font-size: 14px;
  font-weight: 550;
  line-height: 1.45;
  color: #111;
}

.compact .issue {
  font-size: 15px;
  margin-left: 10px;
  margin-right: 10px;
}

.next {
  margin: 10px 10px 0;
  padding: 8px 10px;
  border-radius: 8px;
  background: #f7f4f1;
}

.next span {
  display: block;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: #8a6a55;
}

.next p {
  margin: 3px 0 0;
  font-size: 12px;
  line-height: 1.45;
  color: #3d4a54;
}

.compact .next p {
  font-size: 13px;
}

.acts {
  display: flex;
  align-items: stretch;
  gap: 6px;
  margin-top: 2px;
  padding: 10px 8px 0;
}

.btn {
  flex: 1;
  min-height: 36px;
  border: none;
  border-radius: 8px;
  font-weight: 650;
  font-size: 12px;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.compact .btn {
  min-height: 44px;
  font-size: 13px;
  border-radius: 10px;
}

.go {
  background: #2d9a7f;
  color: #fff;
}

.compact .go {
  background: #07c160;
}

.go-soft {
  background: #e8f6f1;
  color: #1a5c4c;
}

.ghost {
  background: #f4f1ee;
  color: #3d4a54;
}

.done {
  background: #f0eeeb;
  color: #8a969e;
}

.btn:active {
  transform: scale(0.98);
}

.now {
  margin: 6px 10px 10px;
  font-size: 11px;
  line-height: 1.4;
  color: #8a969e;
}

.compact .now {
  font-size: 12px;
  margin-bottom: 12px;
}
</style>
