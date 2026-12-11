/**
 * 画布节点/边基础类型
 * 作用：宏观图谱与闭环图画布共用
 */
export type LayerKind = 'agents' | 'admin' | 'desktop' | 'app' | 'forbid' | 'port' | 'kernel'

export interface FlowNodeData {
  code: string
  title: string
  summary: string
  input?: string
  output?: string
  layer: LayerKind
  forbidden?: boolean
  port?: string
  /** 点击跳转（宏观图谱用 · 不是改属性） */
  href?: string
}

export interface FlowEdgeData {
  payloadId?: string
  payload?: string
  forbidden?: boolean
}
