/**
 * 宏观图谱 · 代码兜底（与 data/macro-layout.golden.json 对齐）
 *
 * 真源优先级见 layoutPersist.ts：
 *   磁盘 live → 黄金副本 → 本文件
 * 本文件仅在「无任何快照」时使用；日常以用户手动钉死的黄金版为准。
 *
 * 入口：双击 cl-desktop → /buddy
 * 钉版说明：用户 2026-09-20 手动修好 · pol-custom/fn-rag/cl-human 故意脱出容器
 */
import { MarkerType, type Edge, type Node } from '@vue-flow/core'
import type { FlowEdgeData, FlowNodeData } from '../../types/flow'

type ND = FlowNodeData & { href?: string }

function group(
  id: string,
  x: number,
  y: number,
  w: number,
  h: number,
  data: ND,
): Node<ND> {
  return {
    id,
    type: 'group',
    position: { x, y },
    data,
    width: w,
    height: h,
    style: { width: `${w}px`, height: `${h}px` },
  }
}

function block(
  id: string,
  parentId: string,
  x: number,
  y: number,
  w: number,
  h: number,
  data: ND,
): Node<ND> {
  return {
    id,
    type: 'block',
    position: { x, y },
    parentNode: parentId,
    extent: 'parent',
    expandParent: false,
    width: w,
    height: h,
    data,
    style: { width: `${w}px`, height: `${h}px` },
  }
}

/** 画布绝对坐标块（故意脱出 group，禁止被 reparent 拉回） */
function freeBlock(
  id: string,
  x: number,
  y: number,
  w: number,
  h: number,
  data: ND,
): Node<ND> {
  return {
    id,
    type: 'block',
    position: { x, y },
    width: w,
    height: h,
    data,
    style: { width: `${w}px`, height: `${h}px` },
  }
}

function arrow(
  id: string,
  source: string,
  target: string,
  label: string,
  opts?: {
    color?: string
    dash?: boolean
    sourceHandle?: string
    targetHandle?: string
  },
): Edge<FlowEdgeData> {
  const color = opts?.color ?? '#a78bfa'
  return {
    id,
    source,
    target,
    sourceHandle: opts?.sourceHandle ?? 'r',
    targetHandle: opts?.targetHandle ?? 'l',
    updatable: true,
    type: 'smoothstep',
    animated: !opts?.dash,
    zIndex: 1001,
    label,
    markerEnd: {
      type: MarkerType.ArrowClosed,
      color,
      width: 10,
      height: 10,
    },
    data: { payload: label },
    style: {
      stroke: color,
      strokeWidth: 1.25,
      ...(opts?.dash ? { strokeDasharray: '4 3' } : {}),
    },
    labelStyle: { fill: 'rgba(232,230,225,.9)', fontSize: 11, fontWeight: 600 },
    labelBgStyle: { fill: '#0e1118', fillOpacity: 0.95 },
    labelBgPadding: [3, 6] as [number, number],
    labelBgBorderRadius: 4,
  }
}

const BW = 118
const BH = 72

/** 坐标来自 macro-layout.golden.json（2026-09-20 用户手动钉版） */
export const macroNodes: Node<ND>[] = [
  group('sys-client', -309.83, -216.77, 1120, 250, {
    code: '客户端',
    title: '控制面',
    summary: '人看建议 · 确认落地 · 薄触发',
    layer: 'desktop',
  }),
  group('sys-server', -305.01, 295.18, 1120, 300, {
    code: '服务端 v1',
    title: 'Agent + 策略 + 管理',
    summary: '克隆 · 关联系数(+历史) · 建议落地',
    layer: 'admin',
  }),

  // 控制面内
  block('cl-desktop', 'sys-client', 56.07, 55.2, BW, BH, {
    code: '桌面端',
    title: 'Ax Buddy PC',
    summary: '主战场 · 确认/发起',
    layer: 'desktop',
    href: '/buddy',
  }),
  block('cl-app', 'sys-client', 55.26, 203.34, BW, BH, {
    code: 'App',
    title: '移动触点',
    summary: '轻确认 · 看进度',
    layer: 'app',
  }),
  block('pol-guide', 'sys-client', 653.69, 153.78, 160, BH, {
    code: 'Agent',
    title: '需求分析拆解/引导落地',
    summary: '等人确认完成',
    layer: 'agents',
  }),

  // 故意脱出：人 / RAG / 自定义研发（相对画布绝对坐标）
  freeBlock('cl-human', 937.64, -67.01, BW, BH, {
    code: '人',
    title: '采纳 / 调整',
    summary: '最终确认落地',
    layer: 'desktop',
  }),
  freeBlock('fn-rag', 850.1, 363.05, 140, BH, {
    code: 'RAG模块',
    title: '功能清单/关联评分存档',
    summary: '点击编辑说明',
    layer: 'admin',
  }),
  freeBlock('pol-custom', 876.63, 520.0, 138, BH, {
    code: '管理策略',
    title: '自定义研发',
    summary: '开发合理通用的适配功能',
    layer: 'admin',
  }),

  // 服务端主链（容器内相对坐标）
  block('ag-clone', 'sys-server', 82.58, 72.03, BW, BH, {
    code: 'Agent',
    title: '业务克隆',
    summary: '单|批 · 肢解复制',
    layer: 'agents',
  }),
  block('fn-blocks', 'sys-server', 349.66, 71.22, BW, BH, {
    code: '产物',
    title: '功能块清单',
    summary: '可复制单元',
    layer: 'admin',
  }),
  block('ag-affinity', 'sys-server', 591.05, 70.42, BW + 16, BH, {
    code: 'Agent',
    title: '关联系数算法',
    summary: '单|批 · 历史重算',
    layer: 'agents',
  }),
  block('fn-scores', 'sys-server', 908.26, 67.21, BW, BH, {
    code: '产物',
    title: '模块关联分',
    summary: '边+比例 · 可追溯',
    layer: 'admin',
  }),
]

/** 边集合来自黄金副本（含用户手动画的跨层线） */
export const macroEdges: Edge<FlowEdgeData>[] = [
  arrow('e1', 'ag-clone', 'fn-blocks', '① 写入'),
  arrow('e2', 'fn-blocks', 'ag-affinity', '② 读', {
    color: 'rgba(91,141,239,.85)',
  }),
  arrow('e3', 'ag-affinity', 'fn-scores', '③ 重算落库'),
  arrow('e4', 'fn-scores', 'fn-rag', '④ 最新分', {
    color: 'rgba(212,180,131,.9)',
  }),
  arrow('e-fn-rag-ag-affinity-1789895244631', 'fn-rag', 'ag-affinity', '回灌/重算关系图谱', {
    color: 'rgba(212,180,131,.8)',
    dash: true,
    sourceHandle: 't',
    targetHandle: 't',
  }),
  arrow('e-fn-rag-pol-custom-1789895927059', 'fn-rag', 'pol-custom', '没有匹配方案', {
    color: 'rgba(201,162,39,.85)',
    sourceHandle: 'b',
    targetHandle: 't',
  }),
  arrow('e-pol-custom-ag-affinity-1789895528029', 'pol-custom', 'fn-blocks', '功能入库', {
    color: 'rgba(91,141,239,.75)',
    dash: true,
    sourceHandle: 'l',
    targetHandle: 'b',
  }),
  arrow('e-fn-blocks-fn-rag-1789895573025', 'fn-blocks', 'fn-rag', '功能说明/应用方案', {
    color: 'rgba(91,141,239,.7)',
    dash: true,
    sourceHandle: 'b',
    targetHandle: 'b',
  }),

  arrow('c-term', 'cl-desktop', 'cl-app', '功能蒸馏版本', {
    color: 'rgba(232,230,225,.55)',
    dash: true,
    sourceHandle: 'b',
    targetHandle: 't',
  }),
  arrow('c-biz', 'cl-desktop', 'pol-guide', '新业务', {
    color: 'rgba(167,139,250,.9)',
    dash: true,
    sourceHandle: 'r',
    targetHandle: 't',
  }),
  arrow('c-confirm', 'pol-guide', 'cl-human', '给人确认', {
    color: 'rgba(61,186,156,.85)',
    dash: true,
    sourceHandle: 'r',
    targetHandle: 'l',
  }),

  arrow('e-cl-desktop-sys-server-1789895459963', 'cl-desktop', 'sys-server', '常规使用', {
    color: 'rgba(167,139,250,.75)',
    dash: true,
    sourceHandle: 'l',
    targetHandle: 'l',
  }),
  arrow('x-pull', 'pol-guide', 'fn-rag', '根据需求调取功能数据', {
    color: 'rgba(91,141,239,.75)',
    dash: true,
    sourceHandle: 'b',
    targetHandle: 't',
  }),
  arrow('e-sys-client-sys-server-1789895037800', 'cl-human', 'sys-server', '功能完成，服务端入库', {
    color: 'rgba(61,186,156,.8)',
    dash: true,
    sourceHandle: 'r',
    targetHandle: 'r',
  }),
  arrow('e-pol-custom-sys-client-1789895103029', 'pol-custom', 'cl-desktop', '同步客户端', {
    color: 'rgba(167,139,250,.7)',
    dash: true,
    sourceHandle: 'b',
    targetHandle: 'l',
  }),
]
