<script setup lang="ts">
/**
 * 功能块节点
 * - 视觉：仅 .block 一层边框，绝对铺满 Vue Flow 节点壳（禁双框）
 * - 缩放：NodeResizer 只留四角手柄（线框 display:none）
 * - 拖拽：空白处可拖；文案 nodrag 可点改
 * - 字号：随宽高 liveScale
 */
import { computed, ref, watch } from 'vue'
import { Handle, Position, useNode, useVueFlow } from '@vue-flow/core'
import { NodeResizer } from '@vue-flow/node-resizer'
import '@vue-flow/node-resizer/dist/style.css'
import NodeTextFields from '../components/NodeTextFields.vue'
import type { FlowNodeData } from '../types/flow'

defineProps<{ data: FlowNodeData }>()

const BASE_W = 118
const BASE_H = 72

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

/** 缩放松手：把实测宽高写回节点，刷新后才能还原 */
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
    BASE_W
  const h =
    parsePx(style.height) ??
    parsePx(node.dimensions?.height) ??
    parsePx(node.height) ??
    BASE_H
  return { w, h }
})

const scale = computed(() => {
  const { w, h } = size.value
  const s = Math.sqrt((w / BASE_W) * (h / BASE_H))
  return Math.min(2.4, Math.max(0.72, s))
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
  <div
    class="block"
    :class="[data.layer, { forbid: data.forbidden }]"
    :style="{ '--s': String(liveScale) }"
  >
    <NodeResizer
      :min-width="88"
      :min-height="52"
      :max-width="480"
      :max-height="320"
      color="rgba(212,180,131,.75)"
      :line-style="{ display: 'none' }"
      @resize-end="onResizeEnd"
    />
    <!--
      关键：同一 position 上 source/target 共用同一 id（如都叫 r）
      Vue Flow 按 id 查 handle 会撞车，边算不出锚点 → 整条边不渲染。
      Loose 模式下每侧只挂一个 source handle，即可双向连接。
    -->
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
      variant="block"
      :scale="liveScale"
      @patch="onPatch"
    />
  </div>
</template>

<style scoped>
/* 绝对铺满父级 .vue-flow__node；overflow 必须 visible，否则 handle 被裁掉 */
.block {
  --s: 1;
  position: absolute;
  inset: 0;
  background: #171b24;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: calc(10px * var(--s));
  padding: calc(8px * var(--s)) calc(10px * var(--s)) calc(7px * var(--s));
  box-sizing: border-box;
  overflow: visible;
}
.block.agents { border-color: rgba(167, 139, 250, 0.55); }
.block.admin { border-color: rgba(91, 141, 239, 0.45); }
.block.kernel { border-color: rgba(91, 141, 239, 0.55); }
.block.desktop { border-color: rgba(61, 186, 156, 0.5); }
.block.app { border-color: rgba(201, 162, 39, 0.5); }
.block.port { border-color: rgba(255, 255, 255, 0.25); }
.block.forbid {
  border-color: rgba(224, 122, 95, 0.55);
  border-style: dashed;
}
/* 锚点：细点示意，悬停再略放大 */
.port {
  width: 5px;
  height: 5px;
  min-width: 5px;
  min-height: 5px;
  background: rgba(232, 230, 225, 0.35);
  border: 1px solid rgba(240, 217, 176, 0.55);
  border-radius: 50%;
  opacity: 0.7;
}
.port:hover {
  width: 7px;
  height: 7px;
  opacity: 1;
  background: #f0d9b0;
  box-shadow: 0 0 0 2px rgba(212, 180, 131, 0.25);
}
</style>
