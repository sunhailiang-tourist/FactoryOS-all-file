<script setup lang="ts">
/**
 * 系统壳容器
 * - 视觉：仅 .group 一层边框，绝对铺满节点壳
 * - 缩放：NodeResizer 只留四角（无线框）
 * - 连线：四边中点锚点（与方块相同，Loose 双向）
 * - 拖拽 / 字号：同 BlockNode
 */
import { computed, ref, watch } from 'vue'
import { Handle, Position, useNode, useVueFlow } from '@vue-flow/core'
import { NodeResizer } from '@vue-flow/node-resizer'
import '@vue-flow/node-resizer/dist/style.css'
import NodeTextFields from '../components/NodeTextFields.vue'
import type { FlowNodeData } from '../types/flow'

defineProps<{ data: FlowNodeData }>()

const BASE = 320

const { node, id } = useNode()
const { updateNodeData, updateNode } = useVueFlow()

function parsePx(v: unknown): number | undefined {
  if (typeof v === 'number' && Number.isFinite(v) && v > 0) return v
  if (typeof v === 'string') {
    const n = Number.parseFloat(v)
    return Number.isFinite(n) && n > 0 ? n : undefined
  }
  return undefined
}

/** 缩放松手：把实测宽高写回节点 width/height/style，否则刷新只剩默认尺寸 */
function onResizeEnd(
  a: unknown,
  b?: { width: number; height: number },
) {
  const params =
    b && typeof b.width === 'number'
      ? b
      : (a as { width: number; height: number })
  if (!params || typeof params.width !== 'number') return
  const w = Math.round(params.width)
  const h = Math.round(params.height)
  updateNode(id, (n) => ({
    ...n,
    width: w,
    height: h,
    style: {
      ...((typeof n.style === 'object' && n.style) || {}),
      width: `${w}px`,
      height: `${h}px`,
    },
  }))
}

const size = computed(() => {
  const style = (node.style ?? {}) as Record<string, unknown>
  const w =
    parsePx(style.width) ??
    parsePx(node.dimensions?.width) ??
    parsePx(node.width) ??
    BASE
  const h =
    parsePx(style.height) ??
    parsePx(node.dimensions?.height) ??
    parsePx(node.height) ??
    BASE
  return { w, h }
})

const scale = computed(() => {
  const { w, h } = size.value
  const s = Math.min(w, h) / BASE
  return Math.min(1.85, Math.max(0.78, s))
})

const tick = ref(0)
watch(
  () => [
    node.style,
    node.width,
    node.height,
    node.dimensions?.width,
    node.dimensions?.height,
    node.resizing,
  ],
  () => {
    tick.value += 1
  },
  { deep: true },
)

const liveScale = computed(() => {
  void tick.value
  return scale.value
})

/** 四边中点：Loose 下每侧一个 source 即可双向连 */
const ports = [
  { id: 'l', position: Position.Left },
  { id: 'r', position: Position.Right },
  { id: 't', position: Position.Top },
  { id: 'b', position: Position.Bottom },
] as const

function onPatch(field: 'code' | 'title' | 'summary', value: string) {
  updateNodeData(id, { [field]: value })
}
</script>

<template>
  <div class="group" :class="data.layer" :style="{ '--s': String(liveScale) }">
    <NodeResizer
      :min-width="200"
      :min-height="160"
      :max-width="1400"
      :max-height="900"
      color="rgba(91,141,239,.55)"
      :line-style="{ display: 'none' }"
      @resize-end="onResizeEnd"
    />
    <Handle
      v-for="p in ports"
      :id="p.id"
      :key="p.id"
      type="source"
      :position="p.position"
      :connectable="true"
      class="port"
    />
    <NodeTextFields
      :data="data"
      variant="group"
      :scale="liveScale"
      @patch="onPatch"
    />
  </div>
</template>

<style scoped>
.group {
  --s: 1;
  position: absolute;
  inset: 0;
  border-radius: calc(14px * var(--s));
  border: 1px solid rgba(255, 255, 255, 0.12);
  padding: calc(10px * var(--s)) calc(12px * var(--s));
  box-sizing: border-box;
  overflow: visible;
  pointer-events: all;
  /* 背景必须全透明，否则会盖住画在节点层之下的连线 */
  background: transparent !important;
}
.group.admin {
  border-color: rgba(91, 141, 239, 0.42);
}
.group.desktop {
  border-color: rgba(61, 186, 156, 0.42);
}
.group.agents {
  border-color: rgba(167, 139, 250, 0.42);
}
.group.app {
  border-color: rgba(201, 162, 39, 0.42);
}
/* 边框中点锚点：细点示意，可拖出连线 */
.port {
  width: 6px;
  height: 6px;
  min-width: 6px;
  min-height: 6px;
  background: rgba(232, 230, 225, 0.4);
  border: 1px solid rgba(145, 180, 255, 0.75);
  border-radius: 50%;
  opacity: 0.75;
  z-index: 8;
}
.port:hover {
  width: 8px;
  height: 8px;
  opacity: 1;
  background: #9ec0ff;
  box-shadow: 0 0 0 2px rgba(91, 141, 239, 0.3);
}
</style>
