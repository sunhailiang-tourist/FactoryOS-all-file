<script setup lang="ts">
/**
 * 节点三行文案 — 外观与原先纯文本一致；字号随 scale 适配模块尺寸
 */
import { computed, nextTick, ref, watch } from 'vue'
import type { FlowNodeData } from '../types/flow'

const props = withDefaults(
  defineProps<{
    data: FlowNodeData
    variant?: 'block' | 'group'
    /** 相对设计基准的缩放（由父节点按宽高计算） */
    scale?: number
  }>(),
  { variant: 'block', scale: 1 },
)

const emit = defineEmits<{
  patch: [field: 'code' | 'title' | 'summary', value: string]
}>()

const s = computed(() => Math.min(2.4, Math.max(0.72, props.scale || 1)))

const codeStyle = computed(() => ({
  fontSize: `${9 * s.value}px`,
  marginBottom: props.variant === 'group' ? '0' : `${2 * s.value}px`,
  letterSpacing: props.variant === 'group' ? '0.06em' : '0.04em',
}))

const titleStyle = computed(() => ({
  fontSize: `${(props.variant === 'group' ? 13 : 12) * s.value}px`,
  marginBottom: props.variant === 'group' ? '0' : `${2 * s.value}px`,
}))

const sumStyle = computed(() => ({
  fontSize: `${10 * s.value}px`,
  marginTop: props.variant === 'group' ? `${2 * s.value}px` : '0',
}))

const headStyle = computed(() =>
  props.variant === 'group'
    ? { gap: `${8 * s.value}px` }
    : undefined,
)

const codeEl = ref<HTMLElement | null>(null)
const titleEl = ref<HTMLElement | null>(null)
const sumEl = ref<HTMLElement | null>(null)

function syncDom() {
  if (codeEl.value && document.activeElement !== codeEl.value) {
    codeEl.value.textContent = props.data.code ?? ''
  }
  if (titleEl.value && document.activeElement !== titleEl.value) {
    titleEl.value.textContent = props.data.title ?? ''
  }
  if (sumEl.value && document.activeElement !== sumEl.value) {
    sumEl.value.textContent = props.data.summary ?? ''
  }
}

watch(() => [props.data.code, props.data.title, props.data.summary], () => {
  void nextTick(syncDom)
}, { immediate: true })

function commit(field: 'code' | 'title' | 'summary', el: HTMLElement | null) {
  if (!el) return
  const text = (el.textContent ?? '').replace(/\n/g, ' ').trim()
  el.textContent = text
  if (text !== (props.data[field] ?? '')) emit('patch', field, text)
}

function onKeydown(ev: KeyboardEvent) {
  if (ev.key === 'Enter') {
    ev.preventDefault()
    ;(ev.target as HTMLElement).blur()
  }
  ev.stopPropagation()
}
</script>

<template>
  <div
    class="lines"
    :class="variant"
    :style="{ '--s': String(s) }"
  >
    <div class="head" :style="headStyle">
      <div
        ref="codeEl"
        class="code mono nodrag nopan"
        :style="codeStyle"
        contenteditable="true"
        spellcheck="false"
        data-placeholder="代号"
        @blur="commit('code', codeEl)"
        @keydown="onKeydown"
      />
      <div
        ref="titleEl"
        class="title nodrag nopan"
        :style="titleStyle"
        contenteditable="true"
        spellcheck="false"
        data-placeholder="标题"
        @blur="commit('title', titleEl)"
        @keydown="onKeydown"
      />
    </div>
    <div
      ref="sumEl"
      class="sum nodrag nopan"
      :style="sumStyle"
      contenteditable="true"
      spellcheck="false"
      data-placeholder="说明"
      @blur="commit('summary', sumEl)"
      @keydown="onKeydown"
    />
  </div>
</template>

<style scoped>
.lines {
  min-width: 0;
  overflow: hidden;
  /* 空白处留给节点拖拽；仅文字行带 nodrag */
  pointer-events: none;
}
.head {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0;
  min-width: 0;
}
.lines.group .head {
  flex-direction: row;
  align-items: baseline;
}
.code,
.title,
.sum {
  margin: 0;
  padding: 0;
  border: none;
  outline: none;
  background: transparent;
  box-shadow: none;
  overflow: hidden;
  text-overflow: ellipsis;
  cursor: text;
  border-radius: 2px;
  max-width: 100%;
  line-height: 1.25;
  pointer-events: auto;
}
.code,
.title {
  white-space: nowrap;
}
.code:empty::before,
.title:empty::before,
.sum:empty::before {
  content: attr(data-placeholder);
  color: rgba(232, 230, 225, 0.22);
}
.code:focus,
.title:focus,
.sum:focus {
  outline: none;
  box-shadow: none;
  white-space: normal;
  overflow: visible;
  text-overflow: clip;
  color: #f0d9b0;
}
.code {
  color: rgba(232, 230, 225, 0.32);
  flex: none;
}
.group .code {
  text-transform: uppercase;
}
.title {
  font-weight: 600;
  color: rgba(232, 230, 225, 0.92);
  min-width: 0;
}
.group .title {
  flex: 1;
}
.sum {
  color: rgba(232, 230, 225, 0.48);
  line-height: 1.35;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  white-space: normal;
}
.group .sum {
  color: rgba(232, 230, 225, 0.36);
}
.mono {
  font-family: 'JetBrains Mono', ui-monospace, monospace;
}
</style>
