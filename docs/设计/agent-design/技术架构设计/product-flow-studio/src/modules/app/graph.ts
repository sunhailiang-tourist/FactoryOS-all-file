/** App 模块 — 阉割面闭环 */
import { e, n, type E, type N } from '../../shared/graphKit'

export const appNodes: N[] = [
  n('ap-tag', 40, 80, {
    code: 'IN',
    title: '端标签',
    summary: 'Catalog 规定何可发起',
    layer: 'port',
    port: 'L2b',
  }),
  n('ap-prog', 280, 80, {
    code: 'IN',
    title: '收 Progress',
    summary: 'PC 已发任务的进度',
    layer: 'port',
    port: 'L5',
  }),
  n('ap-trace', 520, 80, {
    code: 'M1',
    title: '进行中留痕',
    summary: '只看进度 · 无重发起',
    layer: 'app',
  }),
  n('ap-result-in', 280, 280, {
    code: 'IN',
    title: '收 ResultRef',
    summary: '与 PC 同一份产物',
    layer: 'port',
    port: 'L5',
  }),
  n('ap-fetch', 520, 280, {
    code: 'M2',
    title: '路上取结果',
    summary: '打开 · 转发 · 不重跑',
    layer: 'app',
  }),
  n('ap-light', 760, 280, {
    code: 'M3',
    title: '轻任务',
    summary: '批假 / 看报工留痕',
    layer: 'app',
  }),
  n('ap-forbid', 520, 460, {
    code: 'M∅',
    title: '重任务发起',
    summary: '无入口 · 双闸拦截',
    layer: 'forbid',
    forbidden: true,
  }),
  n('ap-reject', 280, 460, {
    code: 'OUT',
    title: 'Create heavy 拒绝',
    summary: '回指运行时禁止边',
    layer: 'port',
    port: 'L∅',
    forbidden: true,
  }),
]

export const appEdges: E[] = [
  e('d1', 'ap-tag', 'ap-trace', { payloadId: 'L2b', payload: '端标签' }),
  e('d2', 'ap-prog', 'ap-trace', { payloadId: 'L5', payload: 'Progress' }),
  e('d3', 'ap-trace', 'ap-fetch', { payload: '完成后' }),
  e('d4', 'ap-result-in', 'ap-fetch', { payloadId: 'L5', payload: 'ResultRef' }),
  e('d5', 'ap-fetch', 'ap-light', { payload: '并行轻批' }),
  e('d6', 'ap-forbid', 'ap-reject', { payloadId: 'L∅', payload: '拒绝', forbidden: true }),
  e('d7', 'ap-tag', 'ap-forbid', { payload: '标为仅PC', forbidden: true }),
]
