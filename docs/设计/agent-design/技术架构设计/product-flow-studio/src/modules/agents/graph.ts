/** Agent 阵容模块 — 工厂 Agent + 运行时角色 闭环 */
import { e, n, type E, type N } from '../../shared/graphKit'

export const agentsNodes: N[] = [
  n('ag-raw', 40, 40, {
    code: 'IN',
    title: '原料',
    summary: '手册 / SOP / 结构证据',
    layer: 'agents',
    output: '给肢解',
  }),
  n('ag-dissect', 280, 40, {
    code: 'A1',
    title: '肢解 Agent',
    summary: '拆功能块 → 动词/SOP/确认点',
    input: '原料',
    output: 'SkillArtifact',
    layer: 'agents',
  }),
  n('ag-match', 520, 40, {
    code: 'A2',
    title: '算法 Agent',
    summary: '关联概率 · 顺序 · 冲突边',
    input: 'Skill 包',
    output: 'AffinityGraph',
    layer: 'agents',
  }),
  n('ag-out', 760, 40, {
    code: 'OUT',
    title: '交给管理端',
    summary: '技能卡 + 关联图（未冻结）',
    layer: 'port',
    port: 'L1',
    output: '→ 管理端',
  }),
  n('ag-recv', 160, 280, {
    code: 'R1',
    title: '接待角色',
    summary: '判：开通/拼装 还是 干一单',
    layer: 'agents',
  }),
  n('ag-compose', 400, 280, {
    code: 'R2',
    title: '拼装角色',
    summary: '只读冻结 Affinity 提案',
    input: 'Affinity',
    output: '开通清单',
    layer: 'agents',
  }),
  n('ag-exec', 640, 280, {
    code: 'R3',
    title: '执行角色',
    summary: '按技能卡出 DslPlan',
    input: '已开通 SOP',
    output: '待确认计划',
    layer: 'agents',
  }),
  n('ag-confirm', 400, 460, {
    code: '门',
    title: '确认面',
    summary: '开通确认 / 这一单确认',
    layer: 'agents',
  }),
  n('ag-kernel', 640, 460, {
    code: '内核',
    title: '治理写路径',
    summary: 'Rule · execution · audit',
    input: '人点头后',
    output: '账本 · Progress',
    layer: 'agents',
  }),
  n('ag-job-in', 40, 460, {
    code: 'IN',
    title: '收 TaskJob',
    summary: '桌面发来的重任务',
    layer: 'port',
    port: 'L4',
  }),
]

export const agentsEdges: E[] = [
  e('a1', 'ag-raw', 'ag-dissect', { payload: '原料' }),
  e('a2', 'ag-dissect', 'ag-match', { payloadId: 'P1', payload: 'Skill包' }),
  e('a3', 'ag-match', 'ag-out', { payloadId: 'L1', payload: 'Skill+Affinity' }),
  e('a4', 'ag-recv', 'ag-compose', { payload: '拼装意图' }),
  e('a5', 'ag-recv', 'ag-exec', { payload: '执行意图' }),
  e('a6', 'ag-compose', 'ag-confirm', { payload: '开通确认' }),
  e('a7', 'ag-exec', 'ag-confirm', { payload: '单据确认' }),
  e('a8', 'ag-confirm', 'ag-kernel', { payload: '放行写' }),
  e('a9', 'ag-job-in', 'ag-kernel', { payloadId: 'L4', payload: 'TaskJob' }),
]
