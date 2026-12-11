<script setup lang="ts">
/**
 * 1v1 实时语音通话全屏层 — 振铃 / 接通 / 实时转写 / 挂断
 * 上游：imStore.startVoiceCall · 下游：挂断生成摘要卡
 */
import { computed, nextTick, ref, watch } from 'vue'
import { imStore as im } from '../../mock/im'

const transcriptEl = ref<HTMLElement | null>(null)

const sess = computed(() => im.voiceCall.value)

const phaseLabel = computed(() => {
  const p = sess.value?.phase
  if (p === 'ringing') return '正在呼叫…'
  if (p === 'connected') return '通话中 · AI 实时转写'
  if (p === 'wrapping') return '正在生成摘要…'
  return ''
})

const elapsedLabel = computed(() => {
  const s = sess.value?.elapsedSec ?? 0
  const m = Math.floor(s / 60)
  const r = s % 60
  return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`
})

watch(
  () => sess.value?.lines.length,
  async () => {
    await nextTick()
    if (transcriptEl.value) transcriptEl.value.scrollTop = transcriptEl.value.scrollHeight
  },
)

function fmtLineAt(at: number) {
  const d = new Date(at)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}
</script>

<template>
  <div v-if="sess" class="call-layer" role="dialog" aria-modal="true" aria-label="语音通话">
    <div class="glow" aria-hidden="true" />
    <header class="top">
      <p class="phase">{{ phaseLabel }}</p>
      <h2>{{ sess.peerName }}</h2>
      <p class="timer">{{ sess.phase === 'ringing' ? '等待接听' : elapsedLabel }}</p>
    </header>

    <div class="avatar-ring" :class="sess.phase">
      <span>{{ sess.peerName.slice(0, 1) }}</span>
    </div>

    <div ref="transcriptEl" class="transcript">
      <p v-if="sess.phase === 'ringing'" class="hint">接通后将实时转写对话内容</p>
      <p v-else-if="!sess.lines.length" class="hint">倾听中…</p>
      <div
        v-for="line in sess.lines"
        :key="line.id"
        class="line"
        :class="{ me: line.fromId === im.meId.value }"
      >
        <div class="meta">
          <strong>{{ line.fromName }}</strong>
          <time>{{ fmtLineAt(line.at) }}</time>
        </div>
        <p>{{ line.text }}</p>
      </div>
    </div>

    <footer class="dock">
      <button
        type="button"
        class="tool"
        :class="{ on: sess.muted }"
        @click="im.toggleCallMute()"
      >
        <span>{{ sess.muted ? '已静音' : '静音' }}</span>
      </button>
      <button
        type="button"
        class="hang"
        :aria-label="sess.phase === 'ringing' ? '取消' : '挂断'"
        @click="sess.phase === 'ringing' ? im.cancelVoiceCall() : im.hangUpVoiceCall()"
      >
        {{ sess.phase === 'ringing' ? '取消' : '挂断' }}
      </button>
      <button
        type="button"
        class="tool"
        :class="{ on: sess.speakerOn }"
        @click="im.toggleCallSpeaker()"
      >
        <span>{{ sess.speakerOn ? '扬声器' : '听筒' }}</span>
      </button>
    </footer>
  </div>
</template>

<style scoped>
.call-layer {
  position: absolute;
  inset: 0;
  z-index: 80;
  display: flex;
  flex-direction: column;
  background: #0f1418;
  color: #f4f6f8;
  overflow: hidden;
}

.glow {
  position: absolute;
  inset: -20% 10% auto;
  height: 42%;
  background: radial-gradient(ellipse at center, rgba(45, 154, 127, 0.28), transparent 70%);
  pointer-events: none;
}

.top {
  position: relative;
  text-align: center;
  padding: 28px 20px 8px;
}

.phase {
  margin: 0;
  font-size: 13px;
  color: rgba(244, 246, 248, 0.62);
}

.top h2 {
  margin: 8px 0 4px;
  font-size: 26px;
  font-weight: 650;
  letter-spacing: 0.02em;
}

.timer {
  margin: 0;
  font-size: 14px;
  font-variant-numeric: tabular-nums;
  color: rgba(244, 246, 248, 0.72);
}

.avatar-ring {
  position: relative;
  align-self: center;
  width: 88px;
  height: 88px;
  margin: 18px 0 12px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: linear-gradient(160deg, #2d9a7f, #1f6f5c);
  font-size: 34px;
  font-weight: 700;
  box-shadow: 0 0 0 0 rgba(45, 154, 127, 0.45);
}

.avatar-ring.ringing {
  animation: pulse-ring 1.4s ease-out infinite;
}

.avatar-ring.connected {
  box-shadow: 0 0 0 6px rgba(45, 154, 127, 0.22);
}

@keyframes pulse-ring {
  0% {
    box-shadow: 0 0 0 0 rgba(45, 154, 127, 0.5);
  }
  70% {
    box-shadow: 0 0 0 18px rgba(45, 154, 127, 0);
  }
  100% {
    box-shadow: 0 0 0 0 rgba(45, 154, 127, 0);
  }
}

.transcript {
  position: relative;
  flex: 1;
  min-height: 0;
  overflow: auto;
  margin: 8px 16px 0;
  padding: 12px 14px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.08);
  -webkit-overflow-scrolling: touch;
}

.hint {
  margin: 24px 0;
  text-align: center;
  color: rgba(244, 246, 248, 0.5);
  font-size: 13px;
}

.line {
  padding: 10px 0;
  border-bottom: 0.5px solid rgba(255, 255, 255, 0.08);
}

.line:last-child {
  border-bottom: none;
}

.line .meta {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin-bottom: 4px;
}

.line strong {
  font-size: 12px;
  font-weight: 700;
  color: #8fd6c2;
}

.line.me strong {
  color: #9ec5ef;
}

.line time {
  font-size: 11px;
  color: rgba(244, 246, 248, 0.4);
  font-variant-numeric: tabular-nums;
}

.line p {
  margin: 0;
  font-size: 14.5px;
  line-height: 1.45;
  color: rgba(244, 246, 248, 0.92);
}

.dock {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-around;
  gap: 12px;
  padding: 18px 24px 28px;
}

.tool {
  min-width: 72px;
  border: none;
  background: rgba(255, 255, 255, 0.08);
  color: rgba(244, 246, 248, 0.88);
  border-radius: 999px;
  padding: 12px 14px;
  font-size: 12px;
  font-weight: 650;
  cursor: pointer;
}

.tool.on {
  background: rgba(255, 255, 255, 0.18);
}

.hang {
  width: 72px;
  height: 72px;
  border: none;
  border-radius: 50%;
  background: #e54d42;
  color: #fff;
  font-size: 15px;
  font-weight: 700;
  cursor: pointer;
  box-shadow: 0 8px 24px rgba(229, 77, 66, 0.35);
}

.hang:active {
  transform: scale(0.96);
}
</style>
