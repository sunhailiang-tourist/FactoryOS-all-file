<script setup lang="ts">
/**
 * 可编辑标签边 — smoothstep 路径 + 中点说明可点改
 * setup 里安全拿 store；渲染本身不依赖 store，避免拖垮线段
 */
import { computed, nextTick, ref, watch } from 'vue'
import {
  BaseEdge,
  EdgeLabelRenderer,
  getSmoothStepPath,
  useVueFlow,
  type EdgeProps,
  type GraphEdge,
} from '@vue-flow/core'
import type { FlowEdgeData } from '../types/flow'

const props = defineProps<EdgeProps<FlowEdgeData>>()

/** 注入优先；命名实例兜底。失败也不抛，保住边可见。 */
function resolveFindEdge(): ((id: string) => GraphEdge | undefined) | null {
  try {
    return useVueFlow().findEdge
  } catch {
    /* fallthrough */
  }
  try {
    return useVueFlow('macro-overview').findEdge
  } catch {
    return null
  }
}

const findEdge = resolveFindEdge()

const path = computed(() =>
  getSmoothStepPath({
    sourceX: props.sourceX,
    sourceY: props.sourceY,
    targetX: props.targetX,
    targetY: props.targetY,
    sourcePosition: props.sourcePosition,
    targetPosition: props.targetPosition,
  }),
)

const labelText = computed(() => {
  if (typeof props.label === 'string' && props.label.length) return props.label
  const payload = props.data?.payload
  return typeof payload === 'string' ? payload : ''
})

const editing = ref(false)
const draft = ref('')
const labelEl = ref<HTMLElement | null>(null)

watch(labelText, (v) => {
  if (!editing.value && labelEl.value && document.activeElement !== labelEl.value) {
    labelEl.value.textContent = v
  }
})

function startEdit(ev: MouseEvent) {
  ev.stopPropagation()
  editing.value = true
  draft.value = labelText.value
  void nextTick(() => {
    const el = labelEl.value
    if (!el) return
    el.textContent = draft.value || ''
    el.focus()
    const range = document.createRange()
    range.selectNodeContents(el)
    const sel = window.getSelection()
    sel?.removeAllRanges()
    sel?.addRange(range)
  })
}

function commit() {
  const el = labelEl.value
  const text = (el?.textContent ?? '').replace(/\s+/g, ' ').trim()
  editing.value = false
  const next = text || '说明'
  if (el) el.textContent = next

  if (!findEdge) return
  const edge = findEdge(props.id)
  if (!edge) return
  const prevPayload = (edge.data as FlowEdgeData | undefined)?.payload
  if (edge.label === next && prevPayload === next) return
  edge.label = next
  edge.data = { ...(edge.data as FlowEdgeData | undefined), payload: next }
}

function onKeydown(ev: KeyboardEvent) {
  if (ev.key === 'Enter') {
    ev.preventDefault()
    ;(ev.target as HTMLElement).blur()
  }
  if (ev.key === 'Escape') {
    ev.preventDefault()
    if (labelEl.value) labelEl.value.textContent = labelText.value
    editing.value = false
    ;(ev.target as HTMLElement).blur()
  }
  ev.stopPropagation()
}
</script>

<template>
  <BaseEdge
    :id="id"
    :path="path[0]"
    :style="style"
    :marker-end="markerEnd"
    :interaction-width="20"
  />
  <EdgeLabelRenderer>
    <div
      class="edge-label nodrag nopan"
      :class="{ editing }"
      :style="{
        transform: `translate(-50%, -50%) translate(${path[1]}px, ${path[2]}px)`,
        pointerEvents: 'all',
      }"
      @mousedown.stop
      @click.stop="startEdit"
    >
      <div
        ref="labelEl"
        class="text"
        :contenteditable="editing"
        spellcheck="false"
        data-placeholder="说明"
        @blur="commit"
        @keydown="onKeydown"
      >
        {{ labelText || '说明' }}
      </div>
    </div>
  </EdgeLabelRenderer>
</template>

<style scoped>
.edge-label {
  position: absolute;
  z-index: 21;
  max-width: 160px;
  padding: 2px 6px;
  border-radius: 4px;
  background: rgba(14, 17, 24, 0.95);
  border: 1px solid rgba(255, 255, 255, 0.1);
  cursor: text;
}
.edge-label.editing {
  border-color: rgba(212, 180, 131, 0.45);
}
.text {
  margin: 0;
  font-size: 11px;
  font-weight: 600;
  color: rgba(232, 230, 225, 0.88);
  line-height: 1.3;
  outline: none;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  min-width: 2em;
}
.text:empty::before {
  content: attr(data-placeholder);
  color: rgba(232, 230, 225, 0.28);
}
</style>
