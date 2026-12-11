/**
 * 边工厂 — 新建关联连线（内置 smoothstep，保证必渲染）
 * 标签可编辑由 Overview 双击边处理，不依赖自定义 edge 组件
 */
import { MarkerType, type Connection, type Edge } from '@vue-flow/core'
import type { FlowEdgeData } from '../types/flow'

export const EDGE_TYPE = 'smoothstep'
/** @deprecated 兼容旧名 */
export const LABELED_EDGE_TYPE = EDGE_TYPE

const DEFAULT_COLOR = '#a78bfa'

export function makeEdgeFromConnection(
  connection: Connection,
  opts?: { label?: string; color?: string },
): Edge<FlowEdgeData> | null {
  if (!connection.source || !connection.target) return null
  if (connection.source === connection.target) return null

  const color = opts?.color ?? DEFAULT_COLOR
  const label = (opts?.label ?? '说明').trim() || '说明'
  const id = `e-${connection.source}-${connection.target}-${Date.now()}`

  return {
    id,
    source: connection.source,
    target: connection.target,
    sourceHandle: connection.sourceHandle ?? undefined,
    targetHandle: connection.targetHandle ?? undefined,
    type: EDGE_TYPE,
    updatable: true,
    animated: true,
    zIndex: 1001,
    label,
    data: { payload: label },
    markerEnd: {
      type: MarkerType.ArrowClosed,
      color,
      width: 10,
      height: 10,
    },
    style: {
      stroke: color,
      strokeWidth: 1.25,
    },
    labelStyle: { fill: 'rgba(232,230,225,.9)', fontSize: 11, fontWeight: 600 },
    labelBgStyle: { fill: '#0e1118', fillOpacity: 0.95 },
    labelBgPadding: [3, 6] as [number, number],
    labelBgBorderRadius: 4,
  }
}

export function isDuplicateConnection(
  edges: Edge[],
  connection: Connection,
): boolean {
  return edges.some(
    (e) =>
      e.source === connection.source &&
      e.target === connection.target &&
      (e.sourceHandle ?? null) === (connection.sourceHandle ?? null) &&
      (e.targetHandle ?? null) === (connection.targetHandle ?? null),
  )
}

/** 统一成内置 smoothstep，并补齐箭头/标签样式（兼容历史 labeled） */
export function normalizeLabeledEdges<T extends Edge>(list: T[]): T[] {
  return list.map((e) => {
    const label =
      (typeof e.label === 'string' && e.label) ||
      (typeof (e.data as FlowEdgeData | undefined)?.payload === 'string'
        ? (e.data as FlowEdgeData).payload!
        : '') ||
      '说明'
    const stroke =
      typeof (e.style as { stroke?: string } | undefined)?.stroke === 'string'
        ? (e.style as { stroke: string }).stroke
        : DEFAULT_COLOR
    const style = {
      ...((e.style as object) ?? {}),
      stroke,
      strokeWidth: 1.25,
    }
    return {
      ...e,
      type: EDGE_TYPE,
      updatable: true,
      zIndex: 1001,
      label,
      data: { ...(e.data as object), payload: label },
      markerEnd: {
        type: MarkerType.ArrowClosed,
        color: stroke,
        width: 10,
        height: 10,
      },
      style,
      labelStyle: { fill: 'rgba(232,230,225,.9)', fontSize: 11, fontWeight: 600 },
      labelBgStyle: { fill: '#0e1118', fillOpacity: 0.95 },
      labelBgPadding: [3, 6] as [number, number],
      labelBgBorderRadius: 4,
    } as T
  })
}
