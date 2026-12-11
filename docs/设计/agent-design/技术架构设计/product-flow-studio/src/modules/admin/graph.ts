/** 管理端模块 — 货架供给闭环 */
import { e, n, type E, type N } from '../../shared/graphKit'

export const adminNodes: N[] = [
  n('ad-in', 40, 80, {
    code: 'IN',
    title: '收 Agent 产物',
    summary: 'SkillArtifact · AffinityGraph',
    layer: 'port',
    port: 'L1',
  }),
  n('ad-review', 280, 80, {
    code: '审',
    title: '专家三选一',
    summary: '丢弃 / 并入 / 立新技能',
    layer: 'admin',
  }),
  n('ad-policy', 520, 80, {
    code: '策',
    title: '货架策略',
    summary: '试用 · 定价 · 端标签 · 拼装池',
    layer: 'admin',
  }),
  n('ad-freeze', 760, 80, {
    code: '闸',
    title: '人审冻结',
    summary: 'AI 不可自动上架',
    layer: 'admin',
  }),
  n('ad-catalog', 520, 280, {
    code: 'OUT',
    title: 'Catalog 发布',
    summary: '对桌面/App 可见',
    layer: 'port',
    port: 'L2',
    output: '→ 桌面 · App',
  }),
  n('ad-probe', 280, 280, {
    code: '针',
    title: '探针抽检',
    summary: '标准意图命中率',
    layer: 'admin',
  }),
  n('ad-tenant', 760, 280, {
    code: 'IN',
    title: '租户部署回写',
    summary: '桌面企业拼装结果',
    layer: 'port',
    port: 'L3',
  }),
  n('ad-affinity-ro', 40, 280, {
    code: 'OUT',
    title: 'Affinity 只读口',
    summary: '给桌面拼装推荐',
    layer: 'port',
    port: 'L3r',
  }),
]

export const adminEdges: E[] = [
  e('b1', 'ad-in', 'ad-review', { payloadId: 'L1', payload: 'Skill+Affinity' }),
  e('b2', 'ad-review', 'ad-policy', { payload: '可上架草案' }),
  e('b3', 'ad-policy', 'ad-freeze', { payload: '策略完备' }),
  e('b4', 'ad-freeze', 'ad-catalog', { payloadId: 'L2', payload: 'Catalog' }),
  e('b5', 'ad-catalog', 'ad-probe', { payload: '抽检' }),
  e('b6', 'ad-probe', 'ad-review', { payload: '打回', forbidden: true }),
  e('b7', 'ad-freeze', 'ad-affinity-ro', { payloadId: 'L3r', payload: '只读图' }),
  e('b8', 'ad-tenant', 'ad-catalog', { payloadId: 'L3', payload: '部署集' }),
]
