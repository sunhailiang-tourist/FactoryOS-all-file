<script setup lang="ts">
/**
 * 多模态气泡 — 文本 / 语音波形+转写 / 图片预览
 */
import type { ChatMessage } from '../mock/types'

defineProps<{
  message: ChatMessage
  /** ios = 手机圆角灰泡；pc = 桌面绿/白泡 */
  tone?: 'pc' | 'ios'
}>()
</script>

<template>
  <div
    class="bubble"
    :class="[message.role, tone || 'pc', message.modality || 'text']"
  >
    <template v-if="message.modality === 'voice'">
      <div class="voice-row">
        <span class="mic" aria-hidden="true">音</span>
        <span class="wave" aria-hidden="true">
          <i /><i /><i /><i /><i />
        </span>
        <span class="sec">{{ (message.voiceSec ?? 2).toFixed(1) }}″</span>
      </div>
      <p class="transcript">{{ message.text }}</p>
    </template>

    <template v-else-if="message.modality === 'image'">
      <div class="img-wrap">
        <img :src="message.imageUrl" :alt="message.text" />
        <span class="src-tag">
          {{ message.imageSource === 'camera' ? '拍照' : '相册' }}
        </span>
      </div>
      <p class="caption">{{ message.text }}</p>
    </template>

    <template v-else>
      {{ message.text }}
    </template>
  </div>
</template>

<style scoped>
.bubble {
  max-width: min(640px, 92%);
  padding: 10px 14px;
  border-radius: 12px;
  font-size: 13.5px;
  line-height: 1.55;
  white-space: pre-wrap;
  word-break: break-word;
}

.bubble.pc.user {
  background: #f4f4f4;
  color: #111;
  border-radius: 18px;
}

.bubble.pc.assistant,
.bubble.pc.system {
  background: transparent;
  color: #111;
  border: none;
  padding-left: 2px;
  padding-right: 2px;
}

.bubble.ios {
  max-width: 78%;
  border-radius: 18px;
  font-size: 17px;
  line-height: 22px;
  letter-spacing: -0.41px;
  border: none;
}

.bubble.ios.user {
  background: #f4f4f4;
  color: #000;
  border-bottom-right-radius: 6px;
}

.bubble.ios.assistant,
.bubble.ios.system {
  background: transparent;
  color: #000;
  border-bottom-left-radius: 6px;
  max-width: 92%;
  padding-left: 4px;
  padding-right: 4px;
}

.voice-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.mic {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.08);
  color: #333;
  font-size: 11px;
  font-weight: 700;
  line-height: 1;
}

.bubble.pc.assistant .mic,
.bubble.ios.assistant .mic {
  background: rgba(16, 163, 127, 0.14);
  color: #0d8a6a;
}

.wave {
  display: inline-flex;
  align-items: flex-end;
  gap: 2px;
  height: 16px;
}

.wave i {
  display: block;
  width: 3px;
  border-radius: 2px;
  background: currentColor;
  opacity: 0.85;
  animation: pulse 1s ease-in-out infinite;
}

.wave i:nth-child(1) {
  height: 6px;
  animation-delay: 0s;
}
.wave i:nth-child(2) {
  height: 12px;
  animation-delay: 0.1s;
}
.wave i:nth-child(3) {
  height: 16px;
  animation-delay: 0.2s;
}
.wave i:nth-child(4) {
  height: 10px;
  animation-delay: 0.3s;
}
.wave i:nth-child(5) {
  height: 7px;
  animation-delay: 0.4s;
}

@keyframes pulse {
  0%,
  100% {
    transform: scaleY(0.7);
    opacity: 0.55;
  }
  50% {
    transform: scaleY(1);
    opacity: 1;
  }
}

.sec {
  font-size: 12px;
  font-weight: 650;
  opacity: 0.9;
}

.bubble.ios .sec {
  font-size: 13px;
}

.transcript {
  margin: 0;
  opacity: 0.95;
  font-size: 0.95em;
}

.img-wrap {
  position: relative;
  margin: -2px -2px 8px;
  border-radius: 10px;
  overflow: hidden;
  background: rgba(0, 0, 0, 0.06);
}

.bubble.ios .img-wrap {
  border-radius: 14px;
  margin: -4px -4px 8px;
}

.img-wrap img {
  display: block;
  width: 100%;
  max-width: 280px;
  height: auto;
  vertical-align: top;
}

.src-tag {
  position: absolute;
  top: 8px;
  left: 8px;
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(0, 0, 0, 0.55);
  color: #fff;
  font-size: 11px;
  font-weight: 600;
}

.bubble.pc.user.voice,
.bubble.ios.user.voice {
  background: #f4f4f4;
  color: #111;
}

.bubble.pc.user.image,
.bubble.ios.user.image {
  background: #f4f4f4;
  color: #111;
  padding: 8px;
}

.caption {
  margin: 0;
  font-size: 0.92em;
  opacity: 0.92;
  white-space: pre-wrap;
}

.bubble.pc.user.image .caption,
.bubble.pc.user.voice .transcript,
.bubble.ios.user.image .caption,
.bubble.ios.user.voice .transcript {
  opacity: 0.92;
}
</style>
