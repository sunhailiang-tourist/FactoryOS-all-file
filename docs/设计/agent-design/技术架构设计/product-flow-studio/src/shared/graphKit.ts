/**
 * 图构建小工具
 */
import type { Edge, Node } from '@vue-flow/core'
import type { FlowEdgeData, FlowNodeData } from '../types/flow'

export type N = Node<FlowNodeData>
export type E = Edge<FlowEdgeData>

export function n(
  id: string,
  x: number,
  y: number,
  data: FlowNodeData,
  w = 200,
): N {
  return {
    id,
    type: data.forbidden ? 'forbid' : data.layer === 'port' ? 'port' : 'block',
    position: { x, y },
    data,
    style: { width: `${w}px` },
  }
}

export function e(
  id: string,
  source: string,
  target: string,
  data: FlowEdgeData,
): E {
  return {
    id,
    source,
    target,
    type: 'smoothstep',
    animated: !data.forbidden,
    label: data.payloadId
      ? `${data.payloadId} · ${data.payload ?? ''}`
      : data.payload,
    data,
    style: data.forbidden
      ? { stroke: '#e07a5f', strokeDasharray: '6 4' }
      : { stroke: 'rgba(255,255,255,.35)' },
    labelStyle: { fill: 'rgba(232,230,225,.72)', fontSize: 10 },
    labelBgStyle: { fill: '#12151c', fillOpacity: 0.92 },
    labelBgPadding: [4, 6] as [number, number],
    labelBgBorderRadius: 4,
  }
}
