/** 桌面端模块 — WorkBuddy 完整终端闭环 */
import { e, n, type E, type N } from '../../shared/graphKit'

export const desktopNodes: N[] = [
  n('dt-office', 40, 60, {
    code: 'C1',
    title: '免费办公',
    summary: '表格/文档 · 非客户可用',
    layer: 'desktop',
  }),
  n('dt-cat-in', 280, 60, {
    code: 'IN',
    title: '读 Catalog',
    summary: '管理端已冻结货架',
    layer: 'port',
    port: 'L2a',
  }),
  n('dt-sop', 520, 60, {
    code: 'C2',
    title: 'SOP 开通/试用',
    summary: 'MES/WMS/OA/ERP 内置块',
    layer: 'desktop',
  }),
  n('dt-ent', 40, 260, {
    code: 'C3',
    title: '企业版入口',
    summary: '免费层看不到 · 开通后亮起',
    layer: 'desktop',
  }),
  n('dt-aff', 280, 260, {
    code: 'IN',
    title: '读 Affinity',
    summary: '按关联概率推荐组合',
    layer: 'port',
    port: 'L3r',
  }),
  n('dt-assemble', 520, 260, {
    code: '拼装',
    title: 'AI 引导配置部署',
    summary: '冲突边排除 · 一键部署',
    layer: 'desktop',
  }),
  n('dt-deploy-out', 760, 260, {
    code: 'OUT',
    title: '部署回写',
    summary: '租户已开通技能集',
    layer: 'port',
    port: 'L3',
  }),
  n('dt-iam', 520, 440, {
    code: 'IAM',
    title: '角色 × 功能块',
    summary: '操作工报工 · 主任确认',
    layer: 'desktop',
  }),
  n('dt-heavy', 280, 440, {
    code: 'C4',
    title: '重任务执行',
    summary: '本机长任务 · 人可离开',
    layer: 'desktop',
  }),
  n('dt-job-out', 40, 440, {
    code: 'OUT',
    title: '发 TaskJob',
    summary: 'capability=heavy · device=pc',
    layer: 'port',
    port: 'L4',
  }),
]

export const desktopEdges: E[] = [
  e('c1', 'dt-office', 'dt-sop', { payload: '发现要报工' }),
  e('c2', 'dt-cat-in', 'dt-sop', { payloadId: 'L2a', payload: 'Catalog' }),
  e('c3', 'dt-sop', 'dt-ent', { payload: '升企业版' }),
  e('c4', 'dt-ent', 'dt-assemble', { payload: '要报工闭环' }),
  e('c5', 'dt-aff', 'dt-assemble', { payloadId: 'L3r', payload: 'Affinity' }),
  e('c6', 'dt-assemble', 'dt-deploy-out', { payloadId: 'L3', payload: '部署集' }),
  e('c7', 'dt-assemble', 'dt-iam', { payload: '配权限' }),
  e('c8', 'dt-iam', 'dt-heavy', { payload: '有权则跑' }),
  e('c9', 'dt-heavy', 'dt-job-out', { payloadId: 'L4', payload: 'TaskJob' }),
]
