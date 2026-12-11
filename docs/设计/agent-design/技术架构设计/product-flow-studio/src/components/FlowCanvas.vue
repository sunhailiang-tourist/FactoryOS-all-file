<script setup lang="ts">
/**
 * 模块画布 — 按 ModuleId 加载独立闭环图；支持拖入/连线/导出
 */
import { computed, markRaw, nextTick, ref, watch } from 'vue'
import { VueFlow, useVueFlow, type Connection, type Edge, type Node } from '@vue-flow/core'
import { Background } from '@vue-flow/background'
import { Controls } from '@vue-flow/controls'
import { MiniMap } from '@vue-flow/minimap'
import '@vue-flow/core/dist/style.css'
import '@vue-flow/core/dist/theme-default.css'
import '@vue-flow/controls/dist/style.css'
import '@vue-flow/minimap/dist/style.css'

import BlockNode from '../nodes/BlockNode.vue'
import ForbidNode from '../nodes/ForbidNode.vue'
import PortNode from '../nodes/PortNode.vue'
import { MODULE_GRAPHS } from '../modules/registry'
import type { ModuleId } from '../shared/contracts/ports'
import type { FlowNodeData, LayerKind } from '../types/flow'

const props = defineProps<{ moduleId: ModuleId }>()
const emit = defineEmits<{
  select: [node: Node<FlowNodeData> | null]
}>()

const nodes = ref<Node[]>([])
const edges = ref<Edge[]>([])

const { onConnect, addEdges, fitView, onNodeClick, onPaneClick, screenToFlowCoordinate, addNodes } =
  useVueFlow()

function load(id: ModuleId) {
  const g = MODULE_GRAPHS[id]
  nodes.value = structuredClone(g.nodes)
  edges.value = structuredClone(g.edges)
  emit('select', null)
  nextTick(() => fitView({ padding: 0.16 }))
}

watch(() => props.moduleId, (id) => load(id), { immediate: true })

onConnect((params: Connection) => {
  addEdges([
    {
      ...params,
      id: `e-${params.source}-${params.target}-${Date.now()}`,
      type: 'smoothstep',
      animated: true,
      label: '自定义联线',
      style: { stroke: 'rgba(255,255,255,.35)' },
    },
  ])
})

onNodeClick(({ node }) => emit('select', node as Node<FlowNodeData>))
onPaneClick(() => emit('select', null))

const nodeTypes = markRaw({
  block: BlockNode,
  forbid: ForbidNode,
  port: PortNode,
}) as never

function onDragOver(ev: DragEvent) {
  ev.preventDefault()
  if (ev.dataTransfer) ev.dataTransfer.dropEffect = 'move'
}

function onDrop(ev: DragEvent) {
  ev.preventDefault()
  const raw = ev.dataTransfer?.getData('application/vueflow')
  if (!raw) return
  const meta = JSON.parse(raw) as {
    layer: LayerKind
    title: string
    code: string
    forbidden?: boolean
    asPort?: boolean
  }
  const position = screenToFlowCoordinate({ x: ev.clientX, y: ev.clientY })
  const id = `n-${Date.now()}`
  addNodes([
    {
      id,
      type: meta.forbidden ? 'forbid' : meta.asPort ? 'port' : 'block',
      position,
      data: {
        code: meta.code,
        title: meta.title,
        summary: '新建 · 在右侧补全职责',
        layer: meta.layer,
        forbidden: meta.forbidden,
        port: meta.asPort ? 'NEW' : undefined,
      } satisfies FlowNodeData,
      style: { width: '200px' },
    },
  ])
}

const hint = computed(() => {
  const m: Record<ModuleId, string> = {
    agents: '紫=Agent内部 · 灰端口=与管理端/桌面交界',
    admin: '蓝=管理策略 · 端口接 Agent 产物与终端 Catalog',
    desktop: '绿=完整终端闭环 · 端口读货架/发 TaskJob',
    app: '金=阉割闭环 · 红虚线=禁止重发起',
    integrate: '只看四模块盒 + L1…L5 / L∅ 联动边',
  }
  return m[props.moduleId]
})

defineExpose({
  exportJson() {
    return JSON.stringify({ moduleId: props.moduleId, nodes: nodes.value, edges: edges.value }, null, 2)
  },
  reset() {
    load(props.moduleId)
  },
  fit() {
    fitView({ padding: 0.16 })
  },
})
</script>

<template>
  <div class="canvas-wrap">
    <div class="hint mono">{{ hint }} · 拖节点 · 锚点拉线 · 滚轮缩放</div>
    <VueFlow
      v-model:nodes="nodes"
      v-model:edges="edges"
      :node-types="nodeTypes"
      :default-viewport="{ zoom: 0.85 }"
      :snap-to-grid="true"
      :snap-grid="[16, 16]"
      fit-view-on-init
      class="flow"
      @dragover="onDragOver"
      @drop="onDrop"
    >
      <Background :gap="20" pattern-color="rgba(255,255,255,0.04)" />
      <Controls position="bottom-left" />
      <MiniMap
        position="bottom-right"
        :mask-color="'rgba(11,13,18,0.75)'"
        :node-color="(n) => {
          const layer = (n.data as FlowNodeData)?.layer
          if (layer === 'agents') return '#a78bfa'
          if (layer === 'admin') return '#5b8def'
          if (layer === 'desktop') return '#3dba9c'
          if (layer === 'app') return '#c9a227'
          if (layer === 'forbid') return '#e07a5f'
          return '#889'
        }"
      />
    </VueFlow>
  </div>
</template>

<style scoped>
.canvas-wrap {
  position: relative;
  flex: 1;
  min-height: 0;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 16px;
  overflow: hidden;
  background: #0e1118;
}
.hint {
  position: absolute;
  z-index: 5;
  top: 12px;
  left: 14px;
  font-size: 10px;
  color: rgba(232, 230, 225, 0.35);
  pointer-events: none;
}
.flow { width: 100%; height: 100%; }
:deep(.vue-flow__controls) {
  background: #171b24;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  box-shadow: none;
}
:deep(.vue-flow__controls-button) {
  background: #171b24;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  fill: rgba(232, 230, 225, 0.7);
}
:deep(.vue-flow__minimap) {
  background: #12151c;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
}
</style>
