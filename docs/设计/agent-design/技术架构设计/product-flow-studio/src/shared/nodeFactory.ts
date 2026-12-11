/**
 * 宏观图谱 — 新增 / 复制节点
 */
import type { Node } from '@vue-flow/core'
import type { FlowNodeData, LayerKind } from '../types/flow'
import { sortParentsFirst } from './containers'

function parsePx(v: unknown): number | undefined {
  if (typeof v === 'number' && Number.isFinite(v)) return v
  if (typeof v === 'string') {
    const n = Number.parseFloat(v)
    return Number.isFinite(n) ? n : undefined
  }
  return undefined
}

export function nodeSize(n: Node): { w: number; h: number } {
  const style = (n.style ?? {}) as Record<string, unknown>
  return {
    w: parsePx(n.width) ?? parsePx(style.width) ?? parsePx(n.dimensions?.width) ?? 118,
    h: parsePx(n.height) ?? parsePx(style.height) ?? parsePx(n.dimensions?.height) ?? 72,
  }
}

function uid(prefix: string) {
  return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`
}

function withSize(n: Node, w: number, h: number): Node {
  return {
    ...n,
    width: w,
    height: h,
    style: { ...((n.style as object) ?? {}), width: `${w}px`, height: `${h}px` },
  }
}

export function makeBlock(opts: {
  parentId?: string
  x: number
  y: number
  layer?: LayerKind
  data?: Partial<FlowNodeData>
}): Node {
  const w = 118
  const h = 72
  const data: FlowNodeData = {
    code: opts.data?.code ?? '模块',
    title: opts.data?.title ?? '新功能块',
    summary: opts.data?.summary ?? '点击编辑说明',
    layer: opts.data?.layer ?? opts.layer ?? 'admin',
  }
  const n: Node = {
    id: uid('block'),
    type: 'block',
    position: { x: opts.x, y: opts.y },
    data,
    extent: opts.parentId ? 'parent' : undefined,
    expandParent: false,
    parentNode: opts.parentId,
  }
  return withSize(n, w, h)
}

export function makeGroup(opts: {
  x: number
  y: number
  layer?: LayerKind
  data?: Partial<FlowNodeData>
}): Node {
  const w = 360
  const h = 240
  const data: FlowNodeData = {
    code: opts.data?.code ?? '容器',
    title: opts.data?.title ?? '新容器',
    summary: opts.data?.summary ?? '拖入小块 · 拖壳带动整组',
    layer: opts.data?.layer ?? opts.layer ?? 'admin',
  }
  return withSize(
    {
      id: uid('group'),
      type: 'group',
      position: { x: opts.x, y: opts.y },
      data,
    },
    w,
    h,
  )
}

export function duplicateBlock(src: Node, offset = 28): Node {
  const { w, h } = nodeSize(src)
  const data = { ...(src.data as FlowNodeData) }
  data.title = `${data.title || '模块'} 副本`
  const n: Node = {
    ...structuredClone(src),
    id: uid('block'),
    selected: true,
    position: { x: src.position.x + offset, y: src.position.y + offset },
    data,
    parentNode: src.parentNode,
    extent: src.parentNode ? 'parent' : undefined,
  }
  return withSize(n, w, h)
}

/** 复制容器及其内部全部小块 */
export function duplicateGroup(src: Node, all: Node[], offset = 48): Node[] {
  const { w, h } = nodeSize(src)
  const newGid = uid('group')
  const data = { ...(src.data as FlowNodeData) }
  data.title = `${data.title || '容器'} 副本`
  const group = withSize(
    {
      ...structuredClone(src),
      id: newGid,
      selected: true,
      position: { x: src.position.x + offset, y: src.position.y + offset },
      data,
      parentNode: undefined,
      extent: undefined,
    },
    w,
    h,
  )
  const kids = all
    .filter((n) => n.parentNode === src.id)
    .map((k, i) => {
      const ks = nodeSize(k)
      const kd = { ...(k.data as FlowNodeData) }
      return withSize(
        {
          ...structuredClone(k),
          id: uid(`block${i}`),
          selected: false,
          parentNode: newGid,
          extent: 'parent',
          expandParent: false,
          position: { ...k.position },
          data: kd,
        },
        ks.w,
        ks.h,
      )
    })
  return [group, ...kids]
}

export function clearSelection(nodes: Node[]): Node[] {
  return nodes.map((n) => ({ ...n, selected: false }))
}

export function applyDuplicates(nodes: Node[], selected: Node[]): Node[] {
  const created: Node[] = []
  const selectedIds = new Set(selected.map((s) => s.id))
  for (const s of selected) {
    if (s.type === 'group') {
      created.push(...duplicateGroup(s, nodes))
    } else if (s.type === 'block' || s.type === 'forbid') {
      // 若父组也被选中复制，跳过子块（已随组复制）
      if (s.parentNode && selectedIds.has(s.parentNode)) continue
      created.push(duplicateBlock(s))
    }
  }
  if (!created.length) return nodes
  return sortParentsFirst([...clearSelection(nodes), ...created])
}
