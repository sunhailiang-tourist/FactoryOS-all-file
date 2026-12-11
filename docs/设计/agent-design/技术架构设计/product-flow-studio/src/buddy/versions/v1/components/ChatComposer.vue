<script setup lang="ts">
/**
 * ChatGPT 式多模态输入条 — + / 思考 / 麦 / 波形通话 · 正在倾听态
 */
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { v1Store as s } from '../mock/store'
import type { ImageSceneId } from '../mock/demo-media'

const props = withDefaults(
  defineProps<{
    /** pc = 桌面胶囊；ios = 手机底栏 */
    tone?: 'pc' | 'ios'
    showThink?: boolean
    showSop?: boolean
  }>(),
  { tone: 'pc', showThink: true, showSop: true },
)

const recording = ref(false)
const recordSec = ref(0)
const plusOpen = ref(false)
const thinkOn = ref(false)
const voiceCall = ref(false)
const dockRoot = ref<HTMLElement | null>(null)
let recordTimer: number | null = null

const scenes = s.listImageScenes()
const hasDraft = computed(() => !!s.draft.value.trim())
const placeholder =
  props.tone === 'ios' ? '询问任何问题' : '有问题，随便问'

function clearTimer() {
  if (recordTimer != null) {
    window.clearInterval(recordTimer)
    recordTimer = null
  }
}

function closePlus() {
  plusOpen.value = false
}

function togglePlus() {
  plusOpen.value = !plusOpen.value
}

/** 点空白处关掉 + 菜单（菜单与加号本身除外） */
function onDocPointerDown(ev: PointerEvent) {
  if (!plusOpen.value) return
  const root = dockRoot.value
  const t = ev.target
  if (!(t instanceof Node) || !root) {
    closePlus()
    return
  }
  if (!root.contains(t)) closePlus()
}

function onSend() {
  if (!hasDraft.value) return
  s.sendText(s.draft.value)
}

function startListen() {
  plusOpen.value = false
  voiceCall.value = false
  recording.value = true
  recordSec.value = 0
  clearTimer()
  recordTimer = window.setInterval(() => {
    recordSec.value = Math.round((recordSec.value + 0.1) * 10) / 10
  }, 100)
}

function cancelListen() {
  recording.value = false
  recordSec.value = 0
  clearTimer()
}

function confirmListen() {
  if (!recording.value) return
  const sec = Math.max(1.2, recordSec.value || 2.4)
  recording.value = false
  clearTimer()
  recordSec.value = 0
  s.sendVoice({ voiceSec: sec })
}

function openVoiceCall() {
  plusOpen.value = false
  voiceCall.value = true
  startListen()
}

function closeVoiceCall() {
  voiceCall.value = false
  cancelListen()
}

function sendPhoto(source: 'camera' | 'album', scene?: ImageSceneId) {
  plusOpen.value = false
  s.sendImage({ source, scene })
}

function onPrimary() {
  if (hasDraft.value) onSend()
  else openVoiceCall()
}

onMounted(() => {
  document.addEventListener('pointerdown', onDocPointerDown, true)
})

onUnmounted(() => {
  clearTimer()
  document.removeEventListener('pointerdown', onDocPointerDown, true)
})
</script>

<template>
  <div
    ref="dockRoot"
    class="dock"
    :class="[tone, { listening: recording, 'call-on': voiceCall }]"
  >
    <!-- 点空白关闭：全屏透明遮罩（在菜单下层） -->
    <div
      v-if="plusOpen && !recording"
      class="plus-backdrop"
      aria-hidden="true"
      @click="closePlus"
    />

    <!-- 「已是新对话」轻提示 -->
    <p v-if="s.newThreadHint.value" class="hint-bar" role="status">
      {{ s.newThreadHint.value }}
    </p>

    <!-- SOP 仍可用，弱化成胶囊上行 -->
    <div v-if="showSop && s.sopChips.value.length && !recording" class="sop">
      <button
        v-for="c in s.sopChips.value"
        :key="c.id"
        type="button"
        class="sop-chip"
        :title="c.intent"
        @click="s.injectSop(c)"
      >
        {{ c.label }}
      </button>
    </div>

    <!-- 语音通话全屏态（orb） -->
    <div v-if="voiceCall" class="call-stage">
      <div class="orb" aria-hidden="true" />
      <p class="call-hint">正在倾听 · 说完点确认</p>
    </div>

    <!-- 正在倾听条 -->
    <div v-if="recording" class="listen-bar">
      <button type="button" class="circ ghost" aria-label="取消" @click="voiceCall ? closeVoiceCall() : cancelListen()">
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M6 6l12 12M18 6L6 18" stroke-linecap="round" />
        </svg>
      </button>
      <div class="listen-mid">
        <span class="mini-wave" aria-hidden="true"><i /><i /><i /><i /><i /></span>
        <span>正在倾听</span>
      </div>
      <button type="button" class="circ solid" aria-label="确认" @click="confirmListen()">
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#fff" stroke-width="2.4">
          <path d="M5 12.5l5 5L19 7" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
      </button>
    </div>

    <!-- 默认胶囊输入 -->
    <div v-else class="capsule-wrap">
      <div class="capsule">
        <button type="button" class="plus" aria-label="添加" @click.stop="togglePlus">
          <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8">
            <path d="M12 5v14M5 12h14" stroke-linecap="round" />
          </svg>
        </button>

        <input
          v-if="tone === 'ios'"
          v-model="s.draft.value"
          class="field"
          type="text"
          :placeholder="placeholder"
          @keydown.enter.prevent="onSend"
          @focus="closePlus"
        />
        <textarea
          v-else
          v-model="s.draft.value"
          class="field"
          rows="1"
          :placeholder="placeholder"
          @keydown.enter.exact.prevent="onSend"
          @focus="closePlus"
        />

        <div class="right-tools">
          <button
            v-if="showThink"
            type="button"
            class="think"
            :class="{ on: thinkOn }"
            @click="thinkOn = !thinkOn; closePlus()"
          >
            <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.6">
              <circle cx="12" cy="10" r="4" />
              <path d="M8 16c1.2 1.5 2.5 2 4 2s2.8-.5 4-2" stroke-linecap="round" />
              <path d="M9 7.5h.01M15 7.5h.01M10.5 11h3" stroke-linecap="round" />
            </svg>
            思考
          </button>

          <button type="button" class="icon-plain" aria-label="语音输入" @click="startListen">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7">
              <rect x="9" y="3" width="6" height="11" rx="3" />
              <path d="M5 11a7 7 0 0014 0M12 18v3" stroke-linecap="round" />
            </svg>
          </button>

          <button
            type="button"
            class="primary"
            :class="{ send: hasDraft, voice: !hasDraft }"
            :aria-label="hasDraft ? '发送' : '语音对话'"
            @click="onPrimary"
          >
            <svg v-if="hasDraft" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#fff" stroke-width="2.2">
              <path d="M12 19V5M6 11l6-6 6 6" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span v-else class="bars" aria-hidden="true"><i /><i /><i /><i /></span>
          </button>
        </div>
      </div>

      <!-- + 展开 -->
      <div v-if="plusOpen" class="plus-sheet" @click.stop>
        <button type="button" class="ps-row" @click="sendPhoto('camera')">
          <span class="ps-ico cam" />
          <div>
            <strong>拍照</strong>
            <em>现场单据 / 看板 / 货箱</em>
          </div>
        </button>
        <button type="button" class="ps-row" @click="sendPhoto('album')">
          <span class="ps-ico album" />
          <div>
            <strong>相册</strong>
            <em>选一张照片让我解析</em>
          </div>
        </button>
        <div class="ps-scenes">
          <button
            v-for="sc in scenes"
            :key="sc.id"
            type="button"
            class="ps-sc"
            @click="sendPhoto('camera', sc.id)"
          >
            {{ sc.label }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.dock {
  position: relative;
  padding: 8px 16px 14px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0) 0%, #fff 28%);
  z-index: 5;
}

.plus-backdrop {
  position: fixed;
  inset: 0;
  z-index: 1;
  background: transparent;
  cursor: default;
}

.capsule-wrap {
  position: relative;
  z-index: 2;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.plus-sheet {
  position: relative;
  z-index: 3;
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 8px;
  border-radius: 18px;
  background: #f7f7f8;
  border: 0.5px solid rgba(0, 0, 0, 0.06);
  box-shadow: 0 8px 28px rgba(0, 0, 0, 0.1);
}

.dock.ios {
  padding: 6px 12px 10px;
  background: #fff;
  border-top: 0.5px solid rgba(0, 0, 0, 0.06);
}

.sop {
  display: flex;
  gap: 6px;
  overflow-x: auto;
  margin-bottom: 8px;
  -webkit-overflow-scrolling: touch;
}

.hint-bar {
  margin: 0 0 8px;
  text-align: center;
  font-size: 12px;
  color: #8a8a8a;
  letter-spacing: 0.01em;
  animation: hint-fade 1.6s ease forwards;
}

@keyframes hint-fade {
  0% {
    opacity: 0;
    transform: translateY(4px);
  }
  12% {
    opacity: 1;
    transform: translateY(0);
  }
  70% {
    opacity: 1;
  }
  100% {
    opacity: 0;
  }
}

.sop-chip {
  flex: 0 0 auto;
  padding: 5px 10px;
  border-radius: 999px;
  border: 0.5px solid rgba(0, 0, 0, 0.08);
  background: rgba(0, 0, 0, 0.03);
  color: #444;
  font-size: 12px;
  white-space: nowrap;
}

.capsule {
  display: flex;
  align-items: center;
  gap: 4px;
  min-height: 52px;
  padding: 6px 8px 6px 10px;
  border-radius: 999px;
  background: #fff;
  border: 0.5px solid rgba(0, 0, 0, 0.1);
  box-shadow:
    0 1px 2px rgba(0, 0, 0, 0.04),
    0 8px 24px rgba(0, 0, 0, 0.06);
}

.dock.ios .capsule {
  min-height: 48px;
  border-radius: 22px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
}

.plus {
  width: 36px;
  height: 36px;
  border: none;
  border-radius: 50%;
  background: transparent;
  color: #6b6b6b;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  flex-shrink: 0;
}

.plus:hover {
  background: rgba(0, 0, 0, 0.05);
  color: #111;
}

.field {
  flex: 1;
  min-width: 0;
  border: none;
  outline: none;
  background: transparent;
  resize: none;
  font-family: inherit;
  font-size: 15px;
  line-height: 22px;
  color: #111;
  padding: 8px 4px;
  max-height: 88px;
}

.dock.ios .field {
  font-size: 17px;
  line-height: 22px;
  letter-spacing: -0.41px;
}

.field::placeholder {
  color: #a8a8a8;
}

.right-tools {
  display: flex;
  align-items: center;
  gap: 2px;
  flex-shrink: 0;
}

.think {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  height: 30px;
  padding: 0 8px;
  border: none;
  border-radius: 999px;
  background: transparent;
  color: #8a8a8a;
  font-size: 12.5px;
  cursor: pointer;
}

.think.on {
  background: rgba(16, 163, 127, 0.12);
  color: #0d8a6a;
}

.icon-plain {
  width: 36px;
  height: 36px;
  border: none;
  border-radius: 50%;
  background: transparent;
  color: #5a5a5a;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.icon-plain:hover {
  background: rgba(0, 0, 0, 0.05);
}

.primary {
  width: 36px;
  height: 36px;
  border: none;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  flex-shrink: 0;
}

.primary.voice {
  background: #10a37f;
}

.dock.ios .primary.voice {
  background: #111;
}

.primary.send {
  background: #10a37f;
}

.bars {
  display: inline-flex;
  align-items: flex-end;
  gap: 2.5px;
  height: 14px;
}

.bars i {
  display: block;
  width: 2.5px;
  border-radius: 2px;
  background: #fff;
  animation: bar 0.9s ease-in-out infinite;
}

.bars i:nth-child(1) {
  height: 6px;
  animation-delay: 0s;
}
.bars i:nth-child(2) {
  height: 12px;
  animation-delay: 0.12s;
}
.bars i:nth-child(3) {
  height: 8px;
  animation-delay: 0.24s;
}
.bars i:nth-child(4) {
  height: 14px;
  animation-delay: 0.08s;
}

@keyframes bar {
  0%,
  100% {
    transform: scaleY(0.55);
  }
  50% {
    transform: scaleY(1);
  }
}

/* + 菜单行项 */
.ps-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 12px;
  border: none;
  border-radius: 14px;
  background: #fff;
  text-align: left;
  cursor: pointer;
}

.ps-row strong {
  display: block;
  font-size: 15px;
  font-weight: 600;
  color: #111;
}

.ps-row em {
  display: block;
  margin-top: 2px;
  font-style: normal;
  font-size: 12px;
  color: #8a8a8a;
}

.ps-ico {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  flex-shrink: 0;
  background: #ececec center / 20px no-repeat;
}

.ps-ico.cam {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23333' stroke-width='1.7'%3E%3Cpath d='M4 8h3l2-2h6l2 2h3v11H4V8z'/%3E%3Ccircle cx='12' cy='13' r='3.5'/%3E%3C/svg%3E");
}

.ps-ico.album {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23333' stroke-width='1.7'%3E%3Crect x='3' y='5' width='18' height='14' rx='2'/%3E%3Ccircle cx='8.5' cy='10' r='1.5'/%3E%3Cpath d='M3 16l5-4 4 3 3-2 6 4'/%3E%3C/svg%3E");
}

.ps-scenes {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 2px 4px 4px;
}

.ps-sc {
  padding: 6px 10px;
  border-radius: 999px;
  border: 0.5px solid rgba(0, 0, 0, 0.1);
  background: #fff;
  font-size: 12px;
  color: #333;
  cursor: pointer;
}

/* 倾听态 */
.listen-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 16px;
  border-radius: 24px 24px 0 0;
  background: #fff;
  box-shadow: 0 -4px 24px rgba(0, 0, 0, 0.06);
}

.dock.pc .listen-bar {
  border-radius: 24px;
  border: 0.5px solid rgba(0, 0, 0, 0.08);
  box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08);
}

.circ {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  flex-shrink: 0;
}

.circ.ghost {
  border: 1px solid rgba(0, 0, 0, 0.12);
  background: #fff;
  color: #111;
}

.circ.solid {
  border: none;
  background: #111;
}

.listen-mid {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  color: #8a8a8a;
  font-size: 14px;
}

.mini-wave {
  display: inline-flex;
  align-items: flex-end;
  gap: 2.5px;
  height: 16px;
}

.mini-wave i {
  width: 2.5px;
  border-radius: 2px;
  background: #b0b0b0;
  animation: bar 0.85s ease-in-out infinite;
}

.mini-wave i:nth-child(1) {
  height: 5px;
}
.mini-wave i:nth-child(2) {
  height: 12px;
  animation-delay: 0.1s;
}
.mini-wave i:nth-child(3) {
  height: 16px;
  animation-delay: 0.2s;
}
.mini-wave i:nth-child(4) {
  height: 9px;
  animation-delay: 0.15s;
}
.mini-wave i:nth-child(5) {
  height: 6px;
  animation-delay: 0.05s;
}

/* 通话 orb */
.call-stage {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  padding: 28px 12px 8px;
}

.orb {
  width: 88px;
  height: 88px;
  border-radius: 50%;
  background:
    radial-gradient(circle at 35% 30%, #c9e8ff 0%, transparent 45%),
    radial-gradient(circle at 70% 65%, #b8a4ff 0%, transparent 50%),
    radial-gradient(circle at 50% 50%, #6ec8ff 0%, #7b6cff 70%, #4a3fcf 100%);
  box-shadow:
    0 0 40px rgba(110, 160, 255, 0.45),
    0 12px 32px rgba(80, 60, 200, 0.25);
  animation: orb 2.4s ease-in-out infinite;
}

@keyframes orb {
  0%,
  100% {
    transform: scale(1);
    filter: brightness(1);
  }
  50% {
    transform: scale(1.06);
    filter: brightness(1.08);
  }
}

.call-hint {
  margin: 0;
  font-size: 13px;
  color: #8a8a8a;
}

.dock.call-on {
  background: #fafafa;
}
</style>
