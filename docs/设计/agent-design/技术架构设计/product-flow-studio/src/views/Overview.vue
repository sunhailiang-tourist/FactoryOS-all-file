<script setup lang="ts">
/**
 * 宏观图谱 — 容器父子 · 行内编辑 · 新增/复制 · 连线锚点持久化
 */
import { computed, markRaw, nextTick, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  VueFlow,
  useVueFlow,
  MarkerType,
  ConnectionMode,
  type Connection,
  type Edge,
  type GraphEdge,
  type Node,
  type NodeMouseEvent,
} from '@vue-flow/core'
import type { FlowNodeData } from '../types/flow'
import { Background } from '@vue-flow/background'
import { Controls } from '@vue-flow/controls'
import '@vue-flow/core/dist/style.css'
import '@vue-flow/core/dist/theme-default.css'
import '@vue-flow/controls/dist/style.css'
import '@vue-flow/node-resizer/dist/style.css'

import BlockNode from '../nodes/BlockNode.vue'
import ForbidNode from '../nodes/ForbidNode.vue'
import GroupNode from '../nodes/GroupNode.vue'
import CanvasContextMenu, {
  type CtxAction,
} from '../components/CanvasContextMenu.vue'
import { macroEdges, macroNodes } from '../modules/macro/graph'
import {
  normalizeContainers,
  sortParentsFirst,
} from '../shared/containers'
import {
  applyDuplicates,
  makeBlock,
  makeGroup,
} from '../shared/nodeFactory'
import {
  EDGE_TYPE,
  isDuplicateConnection,
  makeEdgeFromConnection,
  normalizeLabeledEdges,
} from '../shared/edgeFactory'
import {
  applyEdgeSnap,
  applyLayoutSnap,
  loadBestLayout,
  loadGoldenLayout,
  persistLayout,
} from '../shared/layoutPersist'

const FLOW_ID = 'macro-overview'

const router = useRouter()
const nodes = ref<Node[]>(normalizeContainers(structuredClone(macroNodes) as Node[]))
const edges = ref<Edge[]>(normalizeLabeledEdges(structuredClone(macroEdges) as Edge[]))
const ready = ref(false)
const hydrating = ref(true)
const saveHint = ref('')
const dirty = ref(false)
const saving = ref(false)
const lastSaveOk = ref(true)

/** 双击带 href 的节点下钻；Ax Buddy PC 固定进 /buddy */
function onNodeDoubleClick({ node }: NodeMouseEvent) {
  closeContextMenu()
  if (node.id === 'cl-desktop') {
    router.push({ name: 'buddy' })
    return
  }
  const href = (node.data as FlowNodeData | undefined)?.href
  if (href) router.push(href)
}

/** 右键菜单状态 */
const ctxOpen = ref(false)
const ctxX = ref(0)
const ctxY = ref(0)
const ctxFlowPos = ref({ x: 0, y: 0 })
const ctxHasTarget = ref(false)
const ctxHasEdgeTarget = ref(false)
const ctxEdgeId = ref('')
const ctxEdgeLabel = ref('')

/** 删除确认 */
const deleteConfirmOpen = ref(false)
const deletePendingIds = ref<string[]>([])
const deletePendingEdgeIds = ref<string[]>([])
const deleteLabel = ref('')
/** 用户主动删边时允许 edges 为空，勿自动回填默认图 */
let allowEmptyEdges = false

/** 边标签编辑 */
const edgeEditOpen = ref(false)
const edgeEditId = ref('')
const edgeEditText = ref('')
const edgeEditX = ref(0)
const edgeEditY = ref(0)

const {
  fitView,
  onNodeDragStop,
  updateEdge,
  getSelectedNodes,
  removeNodes,
  screenToFlowCoordinate,
  addSelectedNodes,
  setEdges,
  getEdges,
  getNodes,
} = useVueFlow(FLOW_ID)

const nodeTypes = markRaw({
  block: BlockNode,
  forbid: ForbidNode,
  group: GroupNode,
}) as never

let syncingContainers = false

const selectedCount = computed(() => getSelectedNodes.value.length)

function parseSizePx(v: unknown): number | undefined {
  if (typeof v === 'number' && Number.isFinite(v) && v > 0) return v
  if (typeof v === 'string') {
    const n = Number.parseFloat(v)
    return Number.isFinite(n) && n > 0 ? n : undefined
  }
  return undefined
}

/** 从 VueFlow store 同步位置/宽高到 v-model（缩放只改 dimensions，不落盘会丢） */
function syncNodesFromStore(): Node[] {
  const live = getNodes.value
  const byId = new Map(live.map((n) => [n.id, n]))
  return nodes.value.map((n) => {
    const s = byId.get(n.id)
    if (!s) return n
    const style = (s.style ?? {}) as Record<string, unknown>
    const w =
      parseSizePx(s.dimensions?.width) ??
      parseSizePx(s.width) ??
      parseSizePx(style.width)
    const h =
      parseSizePx(s.dimensions?.height) ??
      parseSizePx(s.height) ??
      parseSizePx(style.height)
    const next: Node = {
      ...n,
      position: { ...s.position },
      parentNode: s.parentNode,
      extent: s.extent,
      data: s.data,
    }
    if (w != null) {
      next.width = w
      next.style = { ...((next.style as object) ?? {}), width: `${w}px` }
    }
    if (h != null) {
      next.height = h
      next.style = { ...((next.style as object) ?? {}), height: `${h}px` }
    }
    return next
  })
}

function markDirty() {
  if (!ready.value || hydrating.value || syncingContainers) return
  dirty.value = true
  lastSaveOk.value = true
  saveHint.value = '有未保存更改 · 请点右下角「确认保存」'
}

/** 右下角手动确认保存：唯一落盘入口（拖拽/缩放不再自动写） */
async function confirmSave() {
  if (!ready.value || hydrating.value || saving.value) return
  saving.value = true
  saveHint.value = '正在保存…'
  try {
    const synced = syncNodesFromStore()
    nodes.value = synced
    await nextTick()
    const result = await persistLayout(synced, edges.value)
    if (!result.ok) {
      lastSaveOk.value = false
      dirty.value = true
      saveHint.value = `保存失败：${result.error ?? '未知错误'}`
      return
    }
    const sample = Object.values(result.snap.nodes).slice(0, 2)
    const sizeHint = sample
      .map((s) => `${Math.round(s.w ?? 0)}×${Math.round(s.h ?? 0)}`)
      .join(' · ')
    dirty.value = false
    lastSaveOk.value = true
    saveHint.value = `已确认保存 · 节点 ${Object.keys(result.snap.nodes).length} · 边 ${Object.keys(result.snap.edges ?? {}).length} · ${sizeHint} · ${new Date().toLocaleTimeString()}`
  } finally {
    saving.value = false
  }
}

async function resetLayout() {
  syncingContainers = true
  hydrating.value = true
  const golden = await loadGoldenLayout()
  if (golden) {
    nodes.value = applyLayoutSnap(macroNodes as Node[], golden)
    commitEdges(applyEdgeSnap(macroEdges as Edge[], golden))
  } else {
    nodes.value = structuredClone(macroNodes) as Node[]
    commitEdges(structuredClone(macroEdges) as Edge[])
  }
  await nextTick()
  syncingContainers = false
  hydrating.value = false
  dirty.value = true
  saveHint.value = '已载入黄金版 · 点右下角「确认保存」写入磁盘'
  nextTick(() => fitView({ padding: 0.1 }))
}

/** 一键强制写回全部默认关联（保留当前节点位置） */
async function forceRestoreEdges() {
  hydrating.value = true
  commitEdges(structuredClone(macroEdges) as Edge[])
  await nextTick()
  hydrating.value = false
  markDirty()
}

/** 把边写入 v-model + VueFlow store；仅空边时才回退默认，禁止用默认条数冲掉用户删边 */
function commitEdges(next: Edge[]) {
  const normalized = normalizeLabeledEdges(next)
  const finalEdges =
    normalized.length > 0
      ? normalized
      : normalizeLabeledEdges(structuredClone(macroEdges) as Edge[])
  // 先写 ref；setEdges 会走 isValidConnection，已修好「排除自身」
  edges.value = finalEdges
  try {
    setEdges(finalEdges)
  } catch {
    /* store 未就绪时仅靠 v-model */
  }
  // 若被错误滤空，立即用刚算的 finalEdges 回填，杜绝「闪一下消失」
  if (getEdges.value.length === 0 && finalEdges.length > 0) {
    edges.value = finalEdges
    try {
      setEdges(finalEdges)
    } catch {
      /* ignore */
    }
  }
  return finalEdges
}

/** 新建关联连线：必须写入 v-model:edges，否则松手即丢 */
function onConnectNew(connection: Connection) {
  if (!connection.source || !connection.target) return
  if (connection.source === connection.target) {
    saveHint.value = '不能连到自身'
    return
  }
  if (isDuplicateConnection(edges.value, connection)) {
    saveHint.value = '已存在相同锚点连线'
    return
  }
  const edge = makeEdgeFromConnection(connection)
  if (!edge) return
  commitEdges([...edges.value, edge])
  void nextTick(() => markDirty())
}

/** 仅用于用户拖线时的即时校验；禁止拿去校验「已有边」（否则 setEdges 会把全图滤空） */
function isValidConnection(connection: Connection): boolean {
  if (!connection.source || !connection.target) return false
  if (connection.source === connection.target) return false
  // Vue Flow 在 setEdges/createGraphEdges 时也会回调本函数，并传入完整 Edge（含 id）
  // 必须排除自身，否则每条现有边都会被判定为「重复」从而被删光 → 页面闪一下线再全没
  const selfId = (connection as Edge).id
  const pool = selfId ? edges.value.filter((e) => e.id !== selfId) : edges.value
  return !isDuplicateConnection(pool, connection)
}

function onEdgeReconnect(payload: { edge: GraphEdge; connection: Connection }) {
  const { edge, connection } = payload
  if (!connection.source || !connection.target) return
  if (connection.source === connection.target) return
  if (
    isDuplicateConnection(
      edges.value.filter((e) => e.id !== edge.id),
      connection,
    )
  ) {
    saveHint.value = '目标锚点已有连线'
    return
  }
  updateEdge(edge, connection, false)
  edges.value = edges.value.map((e) => {
    if (e.id !== edge.id) return e
    return {
      ...e,
      source: connection.source,
      target: connection.target,
      sourceHandle: connection.sourceHandle ?? undefined,
      targetHandle: connection.targetHandle ?? undefined,
      updatable: true,
      type: EDGE_TYPE,
      zIndex: 1001,
    }
  })
  void nextTick(() => markDirty())
}

function onEdgeDoubleClick(payload: { event: MouseEvent; edge: GraphEdge }) {
  const { event, edge } = payload
  event.preventDefault()
  event.stopPropagation()
  edgeEditId.value = edge.id
  edgeEditText.value =
    (typeof edge.label === 'string' && edge.label) ||
    ((edge.data as { payload?: string } | undefined)?.payload ?? '说明')
  edgeEditX.value = Math.min(event.clientX, window.innerWidth - 220)
  edgeEditY.value = Math.min(event.clientY, window.innerHeight - 80)
  edgeEditOpen.value = true
  void nextTick(() => {
    const el = document.getElementById('edge-label-input')
    el?.focus()
    ;(el as HTMLInputElement | null)?.select()
  })
}

function commitEdgeLabel() {
  if (!edgeEditOpen.value || !edgeEditId.value) return
  const next = edgeEditText.value.replace(/\s+/g, ' ').trim() || '说明'
  edges.value = edges.value.map((e) => {
    if (e.id !== edgeEditId.value) return e
    return {
      ...e,
      label: next,
      data: { ...(e.data as object), payload: next },
    }
  })
  edgeEditOpen.value = false
  edgeEditId.value = ''
  void nextTick(() => markDirty())
}

function cancelEdgeLabel() {
  edgeEditOpen.value = false
  edgeEditId.value = ''
}

function selectedGroupId(): string | undefined {
  const sel = getSelectedNodes.value
  const g = sel.find((n) => n.type === 'group')
  if (g) return g.id
  const child = sel.find((n) => n.parentNode)
  return child?.parentNode
}

/** 空白处或节点上右键打开菜单 */
function openContextMenu(ev: MouseEvent, node?: Node) {
  ev.preventDefault()
  ev.stopPropagation()
  ctxFlowPos.value = screenToFlowCoordinate({ x: ev.clientX, y: ev.clientY })
  ctxX.value = Math.min(ev.clientX, window.innerWidth - 180)
  ctxY.value = Math.min(ev.clientY, window.innerHeight - 200)
  ctxHasTarget.value = !!node
  ctxHasEdgeTarget.value = false
  ctxEdgeId.value = ''
  ctxEdgeLabel.value = ''
  if (node && !node.selected) {
    nodes.value = nodes.value.map((n) => ({
      ...n,
      selected: n.id === node.id,
    }))
    addSelectedNodes([node])
  }
  ctxOpen.value = true
}

function closeContextMenu() {
  ctxOpen.value = false
  ctxHasEdgeTarget.value = false
  ctxEdgeId.value = ''
  ctxEdgeLabel.value = ''
}

function onPaneContextMenu(ev: MouseEvent) {
  openContextMenu(ev)
}

function onNodeContextMenu(payload: { event: MouseEvent; node: Node }) {
  openContextMenu(payload.event, payload.node)
}

/** 连线右键 → 删除连线菜单 */
function onEdgeContextMenu(payload: { event: MouseEvent; edge: GraphEdge }) {
  const { event, edge } = payload
  event.preventDefault()
  event.stopPropagation()
  ctxX.value = Math.min(event.clientX, window.innerWidth - 180)
  ctxY.value = Math.min(event.clientY, window.innerHeight - 120)
  ctxHasTarget.value = false
  ctxHasEdgeTarget.value = true
  ctxEdgeId.value = edge.id
  ctxEdgeLabel.value =
    (typeof edge.label === 'string' && edge.label) ||
    ((edge.data as { payload?: string } | undefined)?.payload ?? edge.id)
  ctxOpen.value = true
}

function addBlockAt(flowPos: { x: number; y: number }) {
  const parentId = selectedGroupId()
  let x = flowPos.x
  let y = flowPos.y
  if (parentId) {
    const parent = nodes.value.find((n) => n.id === parentId)
    if (parent) {
      x = flowPos.x - parent.position.x
      y = flowPos.y - parent.position.y
    }
  }
  const n = makeBlock({
    parentId,
    x,
    y,
    layer: parentId?.includes('client') ? 'desktop' : 'admin',
  })
  n.selected = true
  nodes.value = sortParentsFirst([
    ...nodes.value.map((x) => ({ ...x, selected: false })),
    n,
  ])
  void nextTick(() => markDirty())
}

function addGroupAt(flowPos: { x: number; y: number }) {
  const n = makeGroup({ x: flowPos.x, y: flowPos.y, layer: 'admin' })
  n.selected = true
  nodes.value = sortParentsFirst([
    ...nodes.value.map((x) => ({ ...x, selected: false })),
    n,
  ])
  void nextTick(() => markDirty())
}

function duplicateSelected() {
  const sel = getSelectedNodes.value
  if (!sel.length) {
    saveHint.value = '请先选中要复制的方块或容器'
    return
  }
  nodes.value = applyDuplicates(nodes.value, sel)
  void nextTick(() => markDirty())
}

/** 收集待删 id（容器含子节点），弹出确认 */
function requestDeleteSelected() {
  const sel = getSelectedNodes.value
  if (!sel.length) {
    saveHint.value = '请先选中要删除的节点'
    return
  }
  const ids = new Set(sel.map((s) => s.id))
  for (const s of sel) {
    if (s.type === 'group') {
      for (const n of nodes.value) {
        if (n.parentNode === s.id) ids.add(n.id)
      }
    }
  }
  deletePendingIds.value = [...ids]
  deletePendingEdgeIds.value = []
  const names = sel
    .map((s) => (s.data as { title?: string })?.title || s.id)
    .slice(0, 3)
    .join('、')
  const extra = sel.length > 3 ? ` 等 ${sel.length} 项` : ''
  const childHint =
    ids.size > sel.length ? `（含容器内 ${ids.size - sel.length} 个子块）` : ''
  deleteLabel.value = `${names}${extra}${childHint}`
  deleteConfirmOpen.value = true
}

function cancelDelete() {
  deleteConfirmOpen.value = false
  deletePendingIds.value = []
  deletePendingEdgeIds.value = []
  deleteLabel.value = ''
}

function confirmDelete() {
  const ids = new Set(deletePendingIds.value)
  const edgeIds = new Set(deletePendingEdgeIds.value)
  if (!ids.size && !edgeIds.size) {
    cancelDelete()
    return
  }
  if (edgeIds.size) {
    allowEmptyEdges = true
    const next = edges.value.filter((e) => !edgeIds.has(e.id))
    edges.value = next
    try {
      setEdges(next)
    } catch {
      /* ignore */
    }
  }
  if (ids.size) {
    edges.value = edges.value.filter((e) => !ids.has(e.source) && !ids.has(e.target))
    removeNodes([...ids])
    nodes.value = nodes.value.filter((n) => !ids.has(n.id))
  }
  cancelDelete()
  void nextTick(() => {
    allowEmptyEdges = false
    markDirty()
  })
}

/** 右键删连线 → 确认框 */
function requestDeleteEdge() {
  const id = ctxEdgeId.value
  if (!id) {
    saveHint.value = '未选中连线'
    return
  }
  const edge = edges.value.find((e) => e.id === id)
  const label =
    ctxEdgeLabel.value ||
    (typeof edge?.label === 'string' ? edge.label : id)
  deletePendingIds.value = []
  deletePendingEdgeIds.value = [id]
  deleteLabel.value = `连线「${label}」`
  deleteConfirmOpen.value = true
}

function onCtxAction(action: CtxAction) {
  if (action === 'add-block') addBlockAt(ctxFlowPos.value)
  else if (action === 'add-group') addGroupAt(ctxFlowPos.value)
  else if (action === 'duplicate') duplicateSelected()
  else if (action === 'delete') requestDeleteSelected()
  else if (action === 'delete-edge') requestDeleteEdge()
}

onNodeDragStop(() => {
  // 禁止 reparentByContainment；只标脏，等用户点「确认保存」
  markDirty()
})

/** 画布就绪后再投一次边，避免 init 竞态把线冲掉 */
function onFlowInit() {
  if (edges.value.length) {
    commitEdges(edges.value)
  }
  void nextTick(() => {
    const n = document.querySelectorAll('.vue-flow__edge').length
    saveHint.value = `边 ${edges.value.length} · DOM ${n}`
    if (n === 0 && edges.value.length > 0) {
      commitEdges(edges.value)
      saveHint.value = `边已重投 store · ${edges.value.length}`
    }
  })
}

watch(
  nodes,
  () => markDirty(),
  { deep: true },
)

watch(
  edges,
  (list) => {
    // 仅拦截「异常被清空」；用户主动删光连线时放行
    if (ready.value && !hydrating.value && list.length === 0 && !allowEmptyEdges) {
      commitEdges(structuredClone(macroEdges) as Edge[])
      saveHint.value = '检测到边被清空，已自动恢复'
      return
    }
    markDirty()
  },
  { deep: true },
)

onMounted(async () => {
  hydrating.value = true
  const snap = await loadBestLayout()
  syncingContainers = true
  // 禁止 normalizeContainers/reparent：会把用户故意脱出的块（RAG/人/自定义）重挂回组
  nodes.value = applyLayoutSnap(macroNodes as Node[], snap)
  commitEdges(applyEdgeSnap(macroEdges as Edge[], snap))
  await nextTick()
  commitEdges(edges.value)
  syncingContainers = false
  hydrating.value = false
  ready.value = true
  dirty.value = false
  lastSaveOk.value = true
  const domEdges = typeof document !== 'undefined'
    ? document.querySelectorAll('.vue-flow__edge').length
    : -1
  saveHint.value = `已加载 · 边 ${edges.value.length} · DOM ${domEdges} · 改完请点右下角确认保存`
  nextTick(() => {
    fitView({ padding: 0.1 })
    requestAnimationFrame(() => {
      const n = document.querySelectorAll('.vue-flow__edge').length
      if (n === 0 && edges.value.length > 0) {
        commitEdges(edges.value)
        saveHint.value = `边 ${edges.value.length} · 已重投 store · 改完请确认保存`
      } else {
        saveHint.value = `已加载 · 边 ${edges.value.length} · DOM ${n} · 改完请点右下角确认保存`
      }
      dirty.value = false
    })
  })
})

if (typeof window !== 'undefined') {
  window.addEventListener('beforeunload', (e) => {
    if (!dirty.value) return
    e.preventDefault()
    e.returnValue = '有未保存更改'
  })
}
</script>

<template>
  <div class="map" @click="closeContextMenu">
    <div class="bar">
      <span>
        拖/缩放后点顶栏或右下角「确认保存」· 双击「Ax Buddy PC」进桌面 Mock
        <em v-if="saveHint" :class="{ fail: !lastSaveOk, dirty: dirty }">（{{ saveHint }}）</em>
      </span>
      <div class="actions">
        <button
          type="button"
          class="save-bar-btn"
          :class="{ dirty, saving, fail: !lastSaveOk }"
          :disabled="saving"
          @click="confirmSave"
        >
          {{ saving ? '保存中…' : dirty ? '● 确认保存' : '✓ 已保存' }}
        </button>
        <button type="button" class="ghost" @click="forceRestoreEdges">恢复连线</button>
        <button type="button" class="ghost" @click="resetLayout">恢复黄金版</button>
        <button type="button" class="ghost" @click="fitView({ padding: 0.1 })">适配</button>
      </div>
    </div>
    <VueFlow
      :id="FLOW_ID"
      v-model:nodes="nodes"
      v-model:edges="edges"
      :node-types="nodeTypes"
      :nodes-draggable="true"
      :nodes-connectable="true"
      :edges-updatable="true"
      :connection-mode="ConnectionMode.Loose"
      :edge-updater-radius="16"
      :elements-selectable="true"
      :select-nodes-on-drag="false"
      :pan-on-drag="[1, 2]"
      :default-edge-options="{
        type: EDGE_TYPE,
        updatable: true,
        animated: true,
        zIndex: 1001,
        markerEnd: { type: MarkerType.ArrowClosed, color: '#a78bfa', width: 10, height: 10 },
        style: { stroke: '#a78bfa', strokeWidth: 1.25 },
      }"
      fit-view-on-init
      class="flow"
      @init="onFlowInit"
      @connect="onConnectNew"
      @edge-update="onEdgeReconnect"
      @edge-double-click="onEdgeDoubleClick"
      @edge-context-menu="onEdgeContextMenu"
      @pane-context-menu="onPaneContextMenu"
      @node-context-menu="onNodeContextMenu"
      @pane-click="() => { closeContextMenu(); cancelEdgeLabel() }"
      @node-click="closeContextMenu"
      @node-double-click="onNodeDoubleClick"
      @edge-click="closeContextMenu"
    >
      <Background :gap="20" pattern-color="rgba(255,255,255,0.03)" />
      <Controls position="bottom-left" />
    </VueFlow>

    <CanvasContextMenu
      v-if="ctxOpen"
      :x="ctxX"
      :y="ctxY"
      :has-target="ctxHasTarget"
      :has-edge-target="ctxHasEdgeTarget"
      :edge-label="ctxEdgeLabel"
      :selected-count="selectedCount"
      @action="onCtxAction"
      @close="closeContextMenu"
    />

    <div
      v-if="edgeEditOpen"
      class="edge-edit"
      :style="{ left: `${edgeEditX}px`, top: `${edgeEditY}px` }"
      @mousedown.stop
      @click.stop
    >
      <input
        id="edge-label-input"
        v-model="edgeEditText"
        type="text"
        maxlength="40"
        @keydown.enter.prevent="commitEdgeLabel"
        @keydown.escape.prevent="cancelEdgeLabel"
        @blur="commitEdgeLabel"
      />
    </div>

    <div v-if="deleteConfirmOpen" class="modal-mask" @click.self="cancelDelete">
      <div class="modal" role="dialog" aria-modal="true">
        <h3>确认删除</h3>
        <p>将删除：{{ deleteLabel }}</p>
        <p class="warn">删除后请点右下角「确认保存」才会写入磁盘。</p>
        <div class="modal-actions">
          <button type="button" class="ghost" @click="cancelDelete">取消</button>
          <button type="button" class="danger" @click="confirmDelete">确认删除</button>
        </div>
      </div>
    </div>

    <Teleport to="body">
      <button
        type="button"
        class="ax-save-fab"
        :class="{ dirty, saving, fail: !lastSaveOk }"
        :disabled="saving"
        title="确认保存布局到磁盘"
        @click.stop="confirmSave"
      >
        <strong>{{ saving ? '保存中…' : dirty ? '确认保存' : '已保存' }}</strong>
        <span>{{ dirty ? '写入磁盘 · 含容器尺寸' : '刷新也不会丢' }}</span>
      </button>
    </Teleport>
  </div>
</template>

<style scoped>
.map {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: 0 16px 12px;
}
.bar {
  flex: none;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 8px 4px 10px;
  font-size: 12px;
  color: rgba(232, 230, 225, 0.42);
  flex-wrap: wrap;
}
.bar em {
  font-style: normal;
  color: rgba(61, 186, 156, 0.85);
  margin-left: 6px;
}
.bar em.dirty {
  color: rgba(212, 180, 131, 0.95);
}
.bar em.fail {
  color: rgba(232, 100, 100, 0.95);
}

.save-fab {
  display: none;
}

.save-bar-btn {
  padding: 8px 14px !important;
  border-radius: 8px !important;
  border: 1px solid rgba(212, 180, 131, 0.7) !important;
  background: #2a2418 !important;
  color: #e6c68a !important;
  font-size: 13px !important;
  font-weight: 700 !important;
}
.save-bar-btn.dirty {
  background: #c9a227 !important;
  color: #12151c !important;
  border-color: #e6c68a !important;
  animation: save-pulse 1.2s ease-in-out infinite;
}
.save-bar-btn:not(.dirty) {
  border-color: rgba(61, 186, 156, 0.55) !important;
  background: #14241f !important;
  color: #3dba9c !important;
}
.save-bar-btn.fail {
  border-color: #e86464 !important;
  color: #e86464 !important;
}
.save-bar-btn:disabled {
  opacity: 0.7;
  cursor: wait;
}

@keyframes save-pulse {
  0%,
  100% {
    box-shadow: 0 0 0 0 rgba(201, 162, 39, 0.55);
  }
  50% {
    box-shadow: 0 0 0 6px rgba(201, 162, 39, 0);
  }
}

.actions {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.bar button {
  border: 1px solid rgba(212, 180, 131, 0.35);
  border-radius: 999px;
  padding: 6px 12px;
  font-size: 12px;
  color: #f0d9b0;
  background: transparent;
  cursor: pointer;
}
.bar button.ghost {
  border-color: rgba(255, 255, 255, 0.14);
  color: rgba(232, 230, 225, 0.55);
}
.modal-mask {
  position: fixed;
  inset: 0;
  z-index: 10001;
  background: rgba(0, 0, 0, 0.55);
  display: flex;
  align-items: center;
  justify-content: center;
}
.modal {
  width: min(400px, calc(100vw - 32px));
  padding: 20px 22px;
  border-radius: 14px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: #171b24;
  box-shadow: 0 16px 48px rgba(0, 0, 0, 0.5);
}
.modal h3 {
  margin: 0 0 10px;
  font-size: 16px;
  color: rgba(232, 230, 225, 0.95);
}
.modal p {
  margin: 0 0 8px;
  font-size: 13px;
  color: rgba(232, 230, 225, 0.7);
  line-height: 1.5;
}
.modal .warn {
  color: rgba(224, 122, 95, 0.9);
  margin-bottom: 16px;
}
.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
.modal-actions button {
  border-radius: 8px;
  padding: 8px 14px;
  font-size: 13px;
  cursor: pointer;
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: transparent;
  color: rgba(232, 230, 225, 0.75);
}
.modal-actions button.danger {
  border-color: rgba(224, 122, 95, 0.55);
  background: rgba(224, 122, 95, 0.18);
  color: #e07a5f;
}
.flow {
  flex: 1;
  min-height: 0;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 16px;
  background: #0e1118;
  overflow: hidden;
}
.edge-edit {
  position: fixed;
  z-index: 10002;
  padding: 6px;
  border-radius: 8px;
  background: #171b24;
  border: 1px solid rgba(212, 180, 131, 0.45);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
}
.edge-edit input {
  width: 200px;
  border: 0;
  outline: none;
  background: transparent;
  color: rgba(232, 230, 225, 0.92);
  font-size: 13px;
  font-weight: 600;
}
:deep(.vue-flow__node) {
  cursor: grab;
  padding: 0 !important;
  margin: 0 !important;
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  outline: none !important;
  overflow: visible;
}
:deep(.vue-flow__node.selected),
:deep(.vue-flow__node:focus),
:deep(.vue-flow__node:focus-visible) {
  box-shadow: none !important;
  outline: none !important;
  border: none !important;
}
:deep(.vue-flow__node.dragging) {
  cursor: grabbing;
}
/* 父容器不要抬高，否则整块盖住边层；锚点仍须可点 */
:deep(.vue-flow__node-group) {
  z-index: 0 !important;
  background: transparent !important;
}
:deep(.vue-flow__node-group .vue-flow__handle) {
  z-index: 8 !important;
  pointer-events: all !important;
}
:deep(.vue-flow__node-block),
:deep(.vue-flow__node-forbid) {
  z-index: 3 !important;
}
:deep(.vue-flow__node.parent) {
  pointer-events: all;
}
/*
  根因：Vue Flow 默认边 SVG 在节点层之下。
  子节点连线会被父 group 节点矩形完全挡住 → 看起来像「没有连线」。
  把边层抬到节点层之上（仍只对 stroke 接收指针）。
*/
:deep(.vue-flow__nodes) {
  position: absolute !important;
  width: 100%;
  height: 100%;
  left: 0;
  top: 0;
  z-index: 1 !important;
}
:deep(.vue-flow__edges) {
  position: absolute !important;
  width: 100%;
  height: 100%;
  left: 0;
  top: 0;
  z-index: 4 !important;
  overflow: visible !important;
  pointer-events: none !important;
}
:deep(.vue-flow__edge) {
  pointer-events: visibleStroke !important;
}
:deep(.vue-flow__edge-path) {
  stroke-width: 1.25 !important;
  opacity: 1 !important;
}
:deep(.vue-flow__edge-textwrapper) {
  pointer-events: all !important;
  z-index: 5;
}
/* 彻底不渲染缩放线框；四角只留 L 形示意（非大方块） */
:deep(.vue-flow__resize-control.line) {
  display: none !important;
  pointer-events: none !important;
  border: 0 !important;
  width: 0 !important;
  height: 0 !important;
  opacity: 0 !important;
}
:deep(.vue-flow__resize-control.handle) {
  width: 7px !important;
  height: 7px !important;
  border: 0 !important;
  border-radius: 0 !important;
  background: transparent !important;
  box-shadow: none !important;
  opacity: 0.55;
  z-index: 6;
}
:deep(.vue-flow__resize-control.handle:hover) {
  opacity: 1;
}
/* 四角 L 勾：用边框拼示意，避免实心方块 */
:deep(.vue-flow__resize-control.handle.top.left) {
  border-top: 1.5px solid rgba(240, 217, 176, 0.9) !important;
  border-left: 1.5px solid rgba(240, 217, 176, 0.9) !important;
}
:deep(.vue-flow__resize-control.handle.top.right) {
  border-top: 1.5px solid rgba(240, 217, 176, 0.9) !important;
  border-right: 1.5px solid rgba(240, 217, 176, 0.9) !important;
}
:deep(.vue-flow__resize-control.handle.bottom.left) {
  border-bottom: 1.5px solid rgba(240, 217, 176, 0.9) !important;
  border-left: 1.5px solid rgba(240, 217, 176, 0.9) !important;
}
:deep(.vue-flow__resize-control.handle.bottom.right) {
  border-bottom: 1.5px solid rgba(240, 217, 176, 0.9) !important;
  border-right: 1.5px solid rgba(240, 217, 176, 0.9) !important;
}
:deep(.vue-flow__edgeupdater) {
  cursor: crosshair;
}
:deep(.vue-flow__edgeupdater-source),
:deep(.vue-flow__edgeupdater-target) {
  r: 5;
  fill: #f0d9b0;
  stroke: #0b0d12;
  stroke-width: 1.5;
}
:deep(.vue-flow__controls) {
  background: #171b24;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
}
:deep(.vue-flow__controls-button) {
  background: #171b24;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  fill: rgba(232, 230, 225, 0.7);
}
</style>

<!-- Teleport 到 body：必须用非 scoped，否则样式丢失按钮「看不见」 -->
<style>
.ax-save-fab {
  position: fixed !important;
  right: 24px !important;
  bottom: 24px !important;
  z-index: 2147483000 !important;
  display: flex !important;
  flex-direction: column !important;
  align-items: flex-start !important;
  gap: 2px !important;
  min-width: 160px !important;
  padding: 16px 20px !important;
  border: 2px solid #c9a227 !important;
  border-radius: 14px !important;
  background: #1a1710 !important;
  color: #e8e6e1 !important;
  cursor: pointer !important;
  box-shadow: 0 12px 36px rgba(0, 0, 0, 0.55) !important;
  text-align: left !important;
  font-family: inherit !important;
}
.ax-save-fab strong {
  font-size: 16px !important;
  font-weight: 700 !important;
  color: #e6c68a !important;
}
.ax-save-fab span {
  font-size: 11px !important;
  color: rgba(232, 230, 225, 0.5) !important;
}
.ax-save-fab.dirty {
  background: #c9a227 !important;
  border-color: #f0d9b0 !important;
}
.ax-save-fab.dirty strong {
  color: #12151c !important;
}
.ax-save-fab.dirty span {
  color: rgba(18, 21, 28, 0.7) !important;
}
.ax-save-fab:not(.dirty) {
  border-color: #3dba9c !important;
}
.ax-save-fab:not(.dirty) strong {
  color: #3dba9c !important;
}
.ax-save-fab.fail {
  border-color: #e86464 !important;
}
.ax-save-fab.fail strong {
  color: #e86464 !important;
}
.ax-save-fab:disabled {
  opacity: 0.75 !important;
  cursor: wait !important;
}
.ax-save-fab:hover:not(:disabled) {
  filter: brightness(1.1);
}
</style>
