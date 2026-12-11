<script setup lang="ts">
/**
 * S2 转派接应卡 — 指定人确认后责任才转移；可拒绝并回传原因。
 */
import { computed } from 'vue'
import { imStore as im } from '../../mock/im'
import type { ImMessage } from '../../mock/im/types'

const props = defineProps<{
  msg: ImMessage
  compact?: boolean
}>()

const o = computed(() => props.msg.reassignOffer)
const mine = computed(() => im.isAndonOfferTarget(o.value))
const expiredMine = computed(() => im.isExpiredOfferAssignee(o.value))
const pending = computed(() => o.value?.status === 'pending')
const expired = computed(() => o.value?.status === 'expired')
const reach = computed(() => {
  const c = o.value?.channels ?? ['im']
  const map = { im: '群内@', sms: '短信', voice: '外呼' } as const
  return c.map((k) => map[k] ?? k).join(' · ')
})
</script>

<template>
  <article v-if="o" class="offer" :class="{ compact, done: !pending, voided: expired }">
    <p class="k">{{ expired ? '转派已作废' : '转派接应' }}</p>
    <p class="t">
      {{ o.pulledIn ? `Buddy AI 已将 ${o.toName} 拉入本群` : `${o.toName} 在群内` }}
    </p>
    <p class="t2">{{ o.fromName }} 请 {{ o.toName }} 确认接应</p>
    <p class="ch">已触达：{{ reach }}</p>
    <p v-if="expired" class="hint no">超时未接 · 本轮作废 · 不能再接受 · 已记个人异常档</p>
    <p v-else-if="pending && o.timedOut" class="hint no">接应将到期</p>
    <p v-else-if="pending && !mine" class="hint">已 @{{ o.toName }} · 等待确认 · 责任尚未转移</p>
    <p v-else-if="o.status === 'accepted'" class="hint ok">{{ o.toName }} 已接受 · 责任已转移</p>
    <p v-else-if="o.status === 'rejected'" class="hint no">
      {{ o.toName }} 拒绝：{{ o.rejectReason }}
    </p>
    <p v-if="o.timeoutNote" class="hint">超时未接理由：{{ o.timeoutNote }}</p>
    <div v-if="pending && mine" class="acts">
      <button type="button" class="go" @click="im.acceptAndonOffer(o.id)">接受</button>
      <button type="button" class="ghost" @click="im.openAndonReject(o.id)">拒绝</button>
    </div>
    <div v-else-if="expiredMine && !o.timeoutNote" class="acts">
      <button type="button" class="ghost" @click="im.openAndonTimeoutNote(o.id)">补充超时未接理由</button>
    </div>
  </article>
</template>

<style scoped>
.offer {
  width: 280px;
  max-width: 100%;
  padding: 10px 12px 12px;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 0 0 1px rgba(45, 154, 127, 0.18);
}

.offer.compact {
  width: 236px;
}

.offer.voided {
  box-shadow: 0 0 0 1px rgba(155, 28, 28, 0.18);
}

.k {
  margin: 0;
  font-size: 11px;
  font-weight: 700;
  color: #1a5c4c;
}

.t2 {
  margin: 4px 0 0;
  font-size: 13px;
  font-weight: 650;
  line-height: 1.4;
  color: #1a2228;
}

.ch {
  margin: 6px 0 0;
  font-size: 11px;
  color: #8a969e;
}

.hint {
  margin: 8px 0 0;
  font-size: 12px;
  color: #6a757e;
  line-height: 1.4;
}

.hint.ok {
  color: #1a5c4c;
}

.hint.no {
  color: #9b1c1c;
}

.acts {
  display: flex;
  gap: 8px;
  margin-top: 10px;
}

.go,
.ghost {
  flex: 1;
  min-height: 36px;
  padding: 7px 0;
  border: none;
  border-radius: 8px;
  font-weight: 650;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.compact .go,
.compact .ghost {
  min-height: 44px;
  border-radius: 10px;
  font-size: 15px;
}

.go {
  background: #2d9a7f;
  color: #fff;
}

.compact .go {
  background: #07c160;
}

.ghost {
  background: #f4f1ee;
  color: #3d4a54;
}
</style>
