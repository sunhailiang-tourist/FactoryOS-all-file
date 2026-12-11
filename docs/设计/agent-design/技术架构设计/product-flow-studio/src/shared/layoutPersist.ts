/**
 * 宏观图谱布局持久化
 *
 * 真源优先级（防丢版）：
 * 1. data/macro-layout.json（磁盘 · 每次拖拽/改线自动写）
 * 2. localStorage（同会话加速）
 * 3. data/macro-layout.golden.json（用户确认的黄金副本 · 「恢复默认」只回这份）
 * 4. graph.ts 代码默认（仅无任何快照时）
 *
 * 纪律：
 * - 禁止用 generation 抬升作废用户已落盘布局
 * - schema≥5 快照 = 完整真源，不把 graph.ts 缺边「补回」冲掉用户删边
 * - 每次写磁盘前由 Vite 插件备份到 data/backups/
 */
import type { Edge, Node } from '@vue-flow/core'
import { MarkerType } from '@vue-flow/core'
import type { FlowNodeData } from '../types/flow'
import { sortParentsFirst } from './containers'

export const LAYOUT_STORAGE_KEY = 'ax-buddy-macro-layout-v9'
export const LAYOUT_API = '/__layout/macro'
export const LAYOUT_GOLDEN_API = '/__layout/macro/golden'
export const LAYOUT_SCHEMA = 5
/** 仅作元数据标记，不再用于作废旧快照 */
export const LAYOUT_GENERATION = 7

const COMPAT_SCHEMAS = new Set([2, 3, 4, 5])

export type NodeLayoutSnap = {
  x: number
  y: number
  w?: number
  h?: number
  parentId?: string | null
  type?: string
  data?: FlowNodeData
  order?: number
}

export type EdgeLayoutSnap = {
  source: string
  target: string
  sourceHandle?: string | null
  targetHandle?: string | null
  label?: string
  type?: string
  animated?: boolean
  style?: Record<string, unknown>
  data?: unknown
}

export type MacroLayoutPersist = {
  schema: number
  generation?: number
  updatedAt: string
  nodes: Record<string, NodeLayoutSnap>
  edges?: Record<string, EdgeLayoutSnap>
  nodeOrder?: string[]
  pinned?: boolean
  pinNote?: string
}

function parsePx(v: unknown): number | undefined {
  if (typeof v === 'number' && Number.isFinite(v)) return v
  if (typeof v === 'string') {
    const n = Number.parseFloat(v)
    return Number.isFinite(n) ? n : undefined
  }
  return undefined
}

/** 只认 schema；绝不用 generation 丢弃用户磁盘版 */
function isCompatible(snap: MacroLayoutPersist | null | undefined): snap is MacroLayoutPersist {
  return !!snap?.nodes && COMPAT_SCHEMAS.has(snap.schema) && Object.keys(snap.nodes).length > 0
}

function cloneData(data: unknown): FlowNodeData {
  const d = (data ?? {}) as FlowNodeData
  return {
    code: d.code ?? '模块',
    title: d.title ?? '未命名',
    summary: d.summary ?? '',
    layer: d.layer ?? 'admin',
    ...(d.href ? { href: d.href } : {}),
    ...(d.forbidden ? { forbidden: true } : {}),
    ...(d.input ? { input: d.input } : {}),
    ...(d.output ? { output: d.output } : {}),
    ...(d.port ? { port: d.port } : {}),
  }
}

export function snapshotLayout(nodes: Node[], edges: Edge[]): MacroLayoutPersist {
  const nodeMap: Record<string, NodeLayoutSnap> = {}
  const nodeOrder: string[] = []
  nodes.forEach((n, i) => {
    const style = (n.style ?? {}) as Record<string, unknown>
    // 优先 dimensions（NodeResizer 实测），再 width/height，再 style
    const w =
      parsePx(n.dimensions?.width) ?? parsePx(n.width) ?? parsePx(style.width)
    const h =
      parsePx(n.dimensions?.height) ?? parsePx(n.height) ?? parsePx(style.height)
    nodeOrder.push(n.id)
    nodeMap[n.id] = {
      x: n.position.x,
      y: n.position.y,
      parentId: n.parentNode ?? null,
      type: String(n.type ?? 'block'),
      data: cloneData(n.data),
      order: i,
      ...(w != null ? { w } : {}),
      ...(h != null ? { h } : {}),
    }
  })
  const edgeMap: Record<string, EdgeLayoutSnap> = {}
  for (const e of edges) {
    edgeMap[e.id] = {
      source: e.source,
      target: e.target,
      sourceHandle: e.sourceHandle ?? null,
      targetHandle: e.targetHandle ?? null,
      label: typeof e.label === 'string' ? e.label : undefined,
      type: e.type,
      animated: e.animated,
      style: e.style as Record<string, unknown> | undefined,
      data: e.data,
    }
  }
  return {
    schema: LAYOUT_SCHEMA,
    generation: LAYOUT_GENERATION,
    updatedAt: new Date().toISOString(),
    nodes: nodeMap,
    edges: edgeMap,
    nodeOrder,
  }
}

export function snapshotNodes(nodes: Node[]): MacroLayoutPersist {
  return snapshotLayout(nodes, [])
}

function buildNodeFromSnap(id: string, s: NodeLayoutSnap, fallback?: Node): Node {
  const base = fallback ? structuredClone(fallback) : null
  const type = s.type ?? base?.type ?? 'block'
  const data = s.data ? cloneData(s.data) : cloneData(base?.data)
  const w = s.w ?? (type === 'group' ? 320 : 118)
  const h = s.h ?? (type === 'group' ? 220 : 72)
  const node: Node = {
    id,
    type,
    position: { x: s.x, y: s.y },
    data,
    width: w,
    height: h,
    style: { width: `${w}px`, height: `${h}px` },
  }
  if (s.parentId) {
    node.parentNode = s.parentId
    node.extent = 'parent'
    node.expandParent = false
  }
  return node
}

/**
 * 从快照还原节点。
 * 严格尊重 snap.parentId（含 null = 故意脱出容器），禁止几何重挂改写用户版。
 */
export function applyLayoutSnap<T extends Node>(
  defaults: T[],
  snap: MacroLayoutPersist | null | undefined,
): T[] {
  if (!isCompatible(snap)) {
    return defaults.map((n) => structuredClone(n))
  }

  const byDefault = new Map(defaults.map((d) => [d.id, d]))

  if (snap.schema >= 5 && Object.values(snap.nodes).some((s) => s.type && s.data)) {
    const order =
      snap.nodeOrder?.filter((id) => snap.nodes[id]) ??
      Object.entries(snap.nodes)
        .sort((a, b) => (a[1].order ?? 0) - (b[1].order ?? 0))
        .map(([id]) => id)

    const built = order.map((id) => {
      const s = snap.nodes[id]!
      return buildNodeFromSnap(id, s, byDefault.get(id)) as T
    })
    return sortParentsFirst(built)
  }

  return defaults.map((base) => {
    const s = snap.nodes[base.id]
    if (!s) return structuredClone(base)
    const next = structuredClone(base)
    next.position = { x: s.x, y: s.y }
    const style = { ...((next.style as object) ?? {}) } as Record<string, string>
    if (s.w != null) {
      style.width = `${s.w}px`
      next.width = s.w
    }
    if (s.h != null) {
      style.height = `${s.h}px`
      next.height = s.h
    }
    next.style = style
    if (s.data) next.data = cloneData(s.data)
    if (s.parentId) {
      next.parentNode = s.parentId
      next.extent = 'parent'
      next.expandParent = false
    } else {
      next.parentNode = undefined
      next.extent = undefined
    }
    return next
  })
}

/** schema≥5：快照边为完整真源，不把 graph.ts 缺边补回（防冲掉用户删边） */
export function applyEdgeSnap<T extends Edge>(
  defaults: T[],
  snap: MacroLayoutPersist | null | undefined,
): T[] {
  const snapEdges = snap?.edges
  if (!isCompatible(snap) || !snapEdges || Object.keys(snapEdges).length === 0) {
    return defaults.map((e) => structuredClone(e))
  }

  if (snap.schema >= 5) {
    const byDefault = new Map(defaults.map((d) => [d.id, d]))
    return Object.entries(snapEdges).map(([id, s]) => {
      const base = byDefault.get(id)
      if (base) {
        const next = structuredClone(base)
        next.source = s.source
        next.target = s.target
        next.sourceHandle = s.sourceHandle ?? undefined
        next.targetHandle = s.targetHandle ?? undefined
        next.updatable = true
        next.type = 'smoothstep'
        next.zIndex = 1001
        if (s.label != null) {
          next.label = s.label
          next.data = { ...(next.data as object), payload: s.label }
        }
        if (s.style) next.style = s.style as T['style']
        if (typeof s.animated === 'boolean') next.animated = s.animated
        return next
      }
      const stroke =
        typeof s.style?.stroke === 'string' ? s.style.stroke : '#a78bfa'
      const label =
        (typeof s.label === 'string' && s.label) ||
        (typeof (s.data as { payload?: string } | undefined)?.payload === 'string'
          ? (s.data as { payload: string }).payload
          : '说明')
      return {
        id,
        source: s.source,
        target: s.target,
        sourceHandle: s.sourceHandle ?? undefined,
        targetHandle: s.targetHandle ?? undefined,
        type: 'smoothstep',
        animated: s.animated ?? true,
        updatable: true,
        label,
        style: s.style ?? { stroke, strokeWidth: 1.25 },
        data: { ...(typeof s.data === 'object' && s.data ? s.data : {}), payload: label },
        zIndex: 1001,
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: stroke,
          width: 10,
          height: 10,
        },
        labelStyle: { fill: 'rgba(232,230,225,.9)', fontSize: 11, fontWeight: 600 },
        labelBgStyle: { fill: '#0e1118', fillOpacity: 0.95 },
        labelBgPadding: [3, 6] as [number, number],
        labelBgBorderRadius: 4,
      } as T
    })
  }

  return defaults.map((base) => {
    const s = snapEdges[base.id]
    if (!s) return structuredClone(base)
    const next = structuredClone(base)
    next.source = s.source
    next.target = s.target
    next.sourceHandle = s.sourceHandle ?? undefined
    next.targetHandle = s.targetHandle ?? undefined
    next.updatable = true
    return next
  })
}

export function loadFromLocalStorage(): MacroLayoutPersist | null {
  try {
    const raw = localStorage.getItem(LAYOUT_STORAGE_KEY)
    if (!raw) {
      // 兼容上一会话 key，但绝不覆盖磁盘黄金逻辑
      for (const key of [
        'ax-buddy-macro-layout-v8',
        'ax-buddy-macro-layout-v7',
        'ax-buddy-macro-layout-v6',
      ]) {
        const legacy = localStorage.getItem(key)
        if (!legacy) continue
        const parsed = JSON.parse(legacy) as MacroLayoutPersist
        if (isCompatible(parsed)) return parsed
      }
      return null
    }
    const parsed = JSON.parse(raw) as MacroLayoutPersist
    return isCompatible(parsed) ? parsed : null
  } catch {
    return null
  }
}

export function saveToLocalStorage(snap: MacroLayoutPersist): void {
  try {
    localStorage.setItem(LAYOUT_STORAGE_KEY, JSON.stringify(snap))
  } catch {
    /* quota */
  }
}

export async function loadFromDisk(): Promise<MacroLayoutPersist | null> {
  try {
    const res = await fetch(LAYOUT_API, { cache: 'no-store' })
    if (!res.ok) return null
    const parsed = (await res.json()) as MacroLayoutPersist
    return isCompatible(parsed) ? parsed : null
  } catch {
    return null
  }
}

/** 黄金副本：用户确认版，恢复默认只回这里 */
export async function loadGoldenLayout(): Promise<MacroLayoutPersist | null> {
  try {
    const res = await fetch(LAYOUT_GOLDEN_API, { cache: 'no-store' })
    if (!res.ok) return null
    const parsed = (await res.json()) as MacroLayoutPersist
    return isCompatible(parsed) ? parsed : null
  } catch {
    return null
  }
}

export async function saveToDisk(
  snap: MacroLayoutPersist,
): Promise<{ ok: boolean; error?: string }> {
  try {
    const res = await fetch(LAYOUT_API, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(snap),
    })
    if (!res.ok) {
      const text = await res.text()
      return { ok: false, error: `HTTP ${res.status}: ${text}` }
    }
    return { ok: true }
  } catch (e) {
    return { ok: false, error: e instanceof Error ? e.message : String(e) }
  }
}

function edgeCount(snap: MacroLayoutPersist | null): number {
  return snap?.edges ? Object.keys(snap.edges).length : 0
}

export function pickNewer(
  a: MacroLayoutPersist | null,
  b: MacroLayoutPersist | null,
): MacroLayoutPersist | null {
  if (!a) return b
  if (!b) return a
  const newer = a.updatedAt >= b.updatedAt ? a : b
  const older = newer === a ? b : a
  if (edgeCount(newer) === 0 && edgeCount(older) > 0) {
    return { ...newer, schema: LAYOUT_SCHEMA, edges: older.edges }
  }
  return newer
}

/**
 * 加载策略（防丢）：
 * - 磁盘 live 永远优先（跨会话真源）
 * - localStorage 只在无磁盘时作会话缓存
 */
export async function loadBestLayout(): Promise<MacroLayoutPersist | null> {
  const disk = await loadFromDisk()
  if (disk) {
    saveToLocalStorage(disk)
    return disk
  }
  return loadFromLocalStorage()
}

/** 显式钉黄金：仅人工确认后调用 */
export async function pinGoldenLayout(
  nodes: Node[],
  edges: Edge[],
  note: string,
): Promise<{ ok: boolean; error?: string }> {
  const snap: MacroLayoutPersist = {
    ...snapshotLayout(nodes, edges),
    pinned: true,
    pinNote: note,
  }
  saveToLocalStorage(snap)
  try {
    const res = await fetch(LAYOUT_GOLDEN_API, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...snap, confirmPin: true }),
    })
    if (!res.ok) {
      return { ok: false, error: await res.text() }
    }
  } catch (e) {
    return { ok: false, error: e instanceof Error ? e.message : String(e) }
  }
  return saveToDisk(snap)
}

export type PersistResult = {
  snap: MacroLayoutPersist
  ok: boolean
  error?: string
}

/** 手动确认保存专用：写 localStorage + 磁盘，失败必须回报 */
export async function persistLayout(
  nodes: Node[],
  edges: Edge[] = [],
): Promise<PersistResult> {
  let snap = snapshotLayout(nodes, edges)

  if (edgeCount(snap) === 0) {
    const local = loadFromLocalStorage()
    const disk = await loadFromDisk()
    const fallback = pickNewer(local, disk)
    if (fallback && edgeCount(fallback) > 0) {
      snap = { ...snap, edges: fallback.edges }
    }
  }

  saveToLocalStorage(snap)
  const disk = await saveToDisk(snap)
  return { snap, ok: disk.ok, error: disk.error }
}
