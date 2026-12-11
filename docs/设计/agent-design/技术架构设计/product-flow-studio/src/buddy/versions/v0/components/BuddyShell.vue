<script setup lang="ts">
/**
 * Ax Buddy 窗壳 — WorkBuddy 式中心窗
 * 居中 · 高度 80% · 日间护眼 / 夜间切换（仅视觉，不改业务）
 */
import { onMounted, ref, watch } from 'vue'

defineProps<{
  subtitle?: string
}>()

const emit = defineEmits<{
  close: []
}>()

const THEME_KEY = 'ax-buddy-ui-theme'
const isDay = ref(true)

onMounted(() => {
  try {
    const saved = localStorage.getItem(THEME_KEY)
    if (saved === 'night' || saved === 'day') {
      isDay.value = saved === 'day'
    } else {
      // 白天默认日间护眼
      const hour = new Date().getHours()
      isDay.value = hour >= 7 && hour < 19
    }
  } catch {
    isDay.value = true
  }
})

watch(isDay, (v) => {
  try {
    localStorage.setItem(THEME_KEY, v ? 'day' : 'night')
  } catch {
    /* ignore */
  }
})

function toggleTheme() {
  isDay.value = !isDay.value
}
</script>

<template>
  <div class="buddy-stage" :class="{ 'theme-day': isDay, 'theme-night': !isDay }">
    <div class="buddy-glow" aria-hidden="true" />
    <div class="buddy-window">
      <header class="buddy-titlebar">
        <div class="traffic">
          <button type="button" class="dot close" title="返回图谱" @click="emit('close')" />
          <span class="dot dim" />
          <span class="dot dim" />
        </div>
        <div class="title-block">
          <span class="brand">Ax Buddy</span>
          <span v-if="subtitle" class="sub">{{ subtitle }}</span>
        </div>
        <div class="title-actions">
          <slot name="actions" />
          <button
            type="button"
            class="theme-btn"
            :title="isDay ? '切换夜间' : '切换日间护眼'"
            @click="toggleTheme"
          >
            {{ isDay ? '日间护眼' : '夜间' }}
          </button>
          <button type="button" class="back" @click="emit('close')">返回图谱</button>
        </div>
      </header>
      <div class="buddy-body">
        <slot />
      </div>
    </div>
  </div>
</template>

<style scoped>
.buddy-stage {
  position: relative;
  flex: 1;
  min-height: 0;
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  box-sizing: border-box;
  background: transparent;
}

.buddy-stage.theme-day {
  background: transparent;
}

.buddy-glow {
  pointer-events: none;
  position: absolute;
  inset: 18% 22%;
  border-radius: 40px;
  background: rgba(61, 186, 156, 0.06);
  filter: blur(48px);
}

.theme-day .buddy-glow {
  background: rgba(255, 255, 255, 0.35);
}

.buddy-window {
  position: relative;
  z-index: 1;
  width: 70%;
  height: 70%;
  max-width: 70%;
  max-height: 70%;
  min-height: 0;
  display: flex;
  flex-direction: column;
  border-radius: 14px;
  overflow: hidden;
  background: linear-gradient(165deg, #141820 0%, #0e1118 48%, #0c0f15 100%);
  border: 1px solid rgba(255, 255, 255, 0.1);
  box-shadow:
    0 0 0 1px rgba(0, 0, 0, 0.35),
    0 28px 70px rgba(0, 0, 0, 0.4);
  animation: buddy-in 0.45s cubic-bezier(0.22, 1, 0.36, 1) both;
  color: #e8e6e1;
  --bb-text: #e8e6e1;
  --bb-text-soft: rgba(232, 230, 225, 0.82);
  --bb-mute: rgba(232, 230, 225, 0.55);
}

.theme-day .buddy-window {
  background: linear-gradient(165deg, #f8faf9 0%, #f0f4f3 55%, #e8eeec 100%);
  border: 1px solid rgba(55, 75, 80, 0.12);
  box-shadow:
    0 0 0 1px rgba(255, 255, 255, 0.7) inset,
    0 22px 56px rgba(40, 60, 70, 0.14);
  color: #1a2228;
  --bb-text: #1a2228;
  --bb-text-soft: #2f3d48;
  --bb-mute: #4a5560;
}

@keyframes buddy-in {
  from {
    opacity: 0;
    transform: translateY(12px) scale(0.985);
  }
  to {
    opacity: 1;
    transform: none;
  }
}

.buddy-titlebar {
  flex: none;
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 10px 14px;
  background: rgba(255, 255, 255, 0.03);
  border-bottom: 1px solid rgba(255, 255, 255, 0.07);
}

.theme-day .buddy-titlebar {
  background: rgba(255, 255, 255, 0.72);
  border-bottom-color: rgba(55, 75, 80, 0.1);
}

.traffic {
  display: flex;
  gap: 7px;
  padding-left: 4px;
}

.dot {
  width: 11px;
  height: 11px;
  border-radius: 50%;
  border: 0;
  padding: 0;
}

.dot.close {
  background: #ff5f57;
  cursor: pointer;
}

.dot.close:hover {
  filter: brightness(1.1);
}

.dot.dim {
  background: rgba(255, 255, 255, 0.14);
}

.theme-day .dot.dim {
  background: rgba(55, 75, 80, 0.18);
}

.title-block {
  flex: 1;
  display: flex;
  align-items: baseline;
  gap: 10px;
  min-width: 0;
}

.brand {
  font-family: 'Instrument Serif', Georgia, serif;
  font-size: 17px;
  letter-spacing: 0.02em;
}

.theme-day .brand {
  color: #1e2a2e;
}

.sub {
  font-size: 11px;
  color: rgba(232, 230, 225, 0.42);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.theme-day .sub {
  color: #5a6670;
}

.title-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.theme-btn,
.back {
  font-size: 11px;
  padding: 5px 10px;
  border-radius: 6px;
  color: rgba(232, 230, 225, 0.65);
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: rgba(255, 255, 255, 0.04);
}

.theme-btn:hover,
.back:hover {
  color: #e8e6e1;
  border-color: rgba(61, 186, 156, 0.45);
}

.theme-day .theme-btn,
.theme-day .back {
  color: rgba(44, 53, 60, 0.72);
  border-color: rgba(55, 75, 80, 0.14);
  background: rgba(255, 255, 255, 0.85);
}

.theme-day .theme-btn {
  border-color: rgba(45, 154, 127, 0.35);
  color: #2a7a66;
  background: rgba(45, 154, 127, 0.08);
}

.theme-day .theme-btn:hover,
.theme-day .back:hover {
  color: #1e2a2e;
  border-color: rgba(45, 154, 127, 0.5);
}

.buddy-body {
  flex: 1;
  min-height: 0;
  display: flex;
  position: relative;
}

/* —— 日间护眼：子面板颜色覆盖（不改业务结构） —— */
.theme-day :deep(.side) {
  background: rgba(255, 255, 255, 0.55);
  border-right-color: rgba(55, 75, 80, 0.1);
}

.theme-day :deep(.home),
.theme-day :deep(.agents),
.theme-day :deep(.im),
.theme-day :deep(.org),
.theme-day :deep(.roles),
.theme-day :deep(.admin) {
  color: #2c353c;
}

.theme-day :deep(.card),
.theme-day :deep(.panel),
.theme-day :deep(.tasks li),
.theme-day :deep(.personal),
.theme-day :deep(.note-form) {
  background: rgba(255, 255, 255, 0.82);
  border-color: rgba(55, 75, 80, 0.1);
  color: #2c353c;
}

.theme-day :deep(.mode) {
  background: rgba(255, 255, 255, 0.7);
}

.theme-day :deep(.mode button.on) {
  color: #0b0d12;
}

.theme-day :deep(.hint),
.theme-day :deep(.lead),
.theme-day :deep(.mute),
.theme-day :deep(.meta),
.theme-day :deep(.kind),
.theme-day :deep(.domain),
.theme-day :deep(.empty),
.theme-day :deep(.tip),
.theme-day :deep(.kicker),
.theme-day :deep(.title),
.theme-day :deep(.st),
.theme-day :deep(label) {
  color: #4a5560 !important;
}

.theme-day :deep(h2),
.theme-day :deep(h3),
.theme-day :deep(.top),
.theme-day :deep(.hero) {
  color: #1a2228 !important;
}

.theme-day :deep(.list),
.theme-day :deep(.threads),
.theme-day :deep(.tree),
.theme-day :deep(.chat),
.theme-day :deep(.detail),
.theme-day :deep(.composer),
.theme-day :deep(.header-row) {
  border-color: rgba(55, 75, 80, 0.12);
  background: transparent;
}

.theme-day :deep(.row),
.theme-day :deep(.thread),
.theme-day :deep(.node),
.theme-day :deep(.tabs button) {
  color: #1a2228;
  border-color: rgba(55, 75, 80, 0.1);
}

/* 组织树：部门名 / 职位 — 夜间浅色字在日间会看不见 */
.theme-day :deep(.node strong) {
  color: #1a2228 !important;
}

.theme-day :deep(.node.dept strong) {
  color: #2f3d48 !important;
  font-weight: 650;
}

.theme-day :deep(.node span),
.theme-day :deep(.row span),
.theme-day :deep(.thread span),
.theme-day :deep(.card p),
.theme-day :deep(.tasks .meta) {
  color: #4a5560 !important;
}

.theme-day :deep(.row.on),
.theme-day :deep(.thread.on),
.theme-day :deep(.node.on),
.theme-day :deep(.tabs button.on) {
  background: rgba(45, 154, 127, 0.14);
  border-color: rgba(45, 154, 127, 0.32);
  color: #1a2228;
}

.theme-day :deep(.nav-item) {
  color: #3d4a54 !important;
}

.theme-day :deep(.nav-item:hover),
.theme-day :deep(.nav-item.on) {
  background: rgba(45, 154, 127, 0.12);
  color: #1a2228 !important;
}

.theme-day :deep(.mode button) {
  color: #4a5560 !important;
}

.theme-day :deep(.sub) {
  color: #5a6670 !important;
}

.theme-day :deep(input),
.theme-day :deep(textarea),
.theme-day :deep(select) {
  background: #ffffff !important;
  color: #2c353c !important;
  border-color: rgba(55, 75, 80, 0.16) !important;
}

.theme-day :deep(input::placeholder),
.theme-day :deep(textarea::placeholder) {
  color: rgba(44, 53, 60, 0.35);
}

.theme-day :deep(.bubble.user),
.theme-day :deep(.bubble.me),
.theme-day :deep(.bubble.assistant),
.theme-day :deep(.bubble.agent),
.theme-day :deep(.bubble.system) {
  color: #1e2a2e;
}

.theme-day :deep(.bubble.user),
.theme-day :deep(.bubble.me) {
  background: rgba(91, 141, 239, 0.16);
}

.theme-day :deep(.bubble.assistant),
.theme-day :deep(.bubble.agent),
.theme-day :deep(.bubble.system) {
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid rgba(55, 75, 80, 0.08);
}

.theme-day :deep(.qr),
.theme-day :deep(.qr-box),
.theme-day :deep(.drop),
.theme-day :deep(.upload) {
  background: #e4ecea !important;
  color: rgba(44, 53, 60, 0.45) !important;
  border-color: rgba(55, 75, 80, 0.18) !important;
}

.theme-day :deep(.ghost),
.theme-day :deep(.link),
.theme-day :deep(.linkish) {
  color: #2a7a66 !important;
}

.theme-day :deep(.toast) {
  background: rgba(255, 255, 255, 0.95);
  color: #2c353c;
  border-color: rgba(45, 154, 127, 0.35);
  box-shadow: 0 8px 24px rgba(40, 60, 70, 0.12);
}

.theme-day :deep(.tag) {
  color: #2a7a66;
}
</style>
