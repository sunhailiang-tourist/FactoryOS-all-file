/**
 * Ax Buddy Mock 种子数据
 * 作用：办公 Agent · 组织树 · IM · 企业 · 角色台 演示仓
 */
import type {
  ChatTurn,
  Enterprise,
  ImThread,
  OfficeAgent,
  OrgNode,
  RoleTask,
} from './types'

export const SEED_AGENTS: OfficeAgent[] = [
  {
    id: 'ag-oa',
    name: 'OA 办事助手',
    tagline: '请假 · 用章 · 会议纪要',
    domain: 'oa',
    status: 'needs_confirm',
    lastHint: '拟好「请假申请」草稿，待你确认提交',
  },
  {
    id: 'ag-fin',
    name: '财务对账助手',
    tagline: '发票 · 报销 · 月结摘要',
    domain: 'finance',
    status: 'idle',
    lastHint: '本月待核销 12 张发票',
  },
  {
    id: 'ag-mes',
    name: 'MES 产线助手',
    tagline: '工单 · 异常 · 进度',
    domain: 'mes',
    status: 'running',
    lastHint: '线体 B 工单 WO-8842 延误风险 ↑',
  },
  {
    id: 'ag-hr',
    name: '人事通',
    tagline: '入职 · 考勤 · 编制',
    domain: 'hr',
    status: 'idle',
    lastHint: '3 人待补齐合同附件',
  },
  {
    id: 'ag-gen',
    name: '通用办公',
    tagline: '搜文档 · 写纪要 · 提醒',
    domain: 'general',
    status: 'idle',
    lastHint: '今日 2 条待办到期',
  },
]

export const SEED_AGENT_CHATS: Record<string, ChatTurn[]> = {
  'ag-oa': [
    {
      id: 't1',
      role: 'system',
      text: '已连接企业「哈森示范工厂」· 角色：行政',
      at: '09:12',
    },
    {
      id: 't2',
      role: 'user',
      text: '帮我请明天下午半天假，事由：体检',
      at: '09:13',
    },
    {
      id: 't3',
      role: 'agent',
      text: '已生成请假单：明天 14:00–18:00 · 事由体检 · 审批链：直属主管 → 人事。确认后走 Shadow 提交（演示无真实写）。',
      at: '09:13',
      confirm: { label: '确认提交请假', done: false },
    },
  ],
  'ag-mes': [
    {
      id: 'm1',
      role: 'agent',
      text: '监测到 WO-8842 物料齐套率 78%，预计延迟 1.5h。建议：调拨仓位 C-12 或改排次日首件。',
      at: '10:02',
      confirm: { label: '采纳调拨建议', done: false },
    },
  ],
}

export const SEED_ORG: OrgNode = {
  id: 'root',
  name: '哈森示范工厂',
  children: [
    {
      id: 'd-admin',
      name: '综合管理部',
      children: [
        { id: 'u-li', name: '李敏', title: '行政主管' },
        { id: 'u-wang', name: '王倩', title: '人事专员' },
      ],
    },
    {
      id: 'd-fin',
      name: '财务部',
      children: [
        { id: 'u-chen', name: '陈磊', title: '财务经理' },
        { id: 'u-zhao', name: '赵婷', title: '出纳' },
      ],
    },
    {
      id: 'd-mes',
      name: '制造中心',
      children: [
        { id: 'u-sun', name: '孙工', title: '生产主管' },
        { id: 'u-zhou', name: '周涛', title: '线长 · 线体 B' },
      ],
    },
  ],
}

export const SEED_IM: ImThread[] = [
  {
    id: 'im-1',
    title: '李敏',
    kind: 'direct',
    unread: 1,
    preview: '请假单我这边先看一眼',
    messages: [
      { id: 'i1', role: 'user', text: '下午请假单麻烦留意一下', at: '09:20' },
      {
        id: 'i2',
        role: 'agent',
        text: '请假单我这边先看一眼',
        at: '09:21',
      },
    ],
  },
  {
    id: 'im-2',
    title: '线体 B · 异常群',
    kind: 'group',
    unread: 3,
    preview: '孙工：WO-8842 物料催一下',
    messages: [
      {
        id: 'g1',
        role: 'system',
        text: '群已创建 · 制造中心',
        at: '昨天',
      },
      {
        id: 'g2',
        role: 'agent',
        text: '孙工：WO-8842 物料催一下',
        at: '10:05',
      },
    ],
  },
  {
    id: 'im-3',
    title: '财务月结群',
    kind: 'group',
    unread: 0,
    preview: '本周五锁账提醒已发出',
    messages: [
      {
        id: 'f1',
        role: 'agent',
        text: '本周五锁账提醒已发出',
        at: '周一',
      },
    ],
  },
]

export const SEED_ENTERPRISES: Enterprise[] = [
  {
    id: 'ent-hasen',
    name: '哈森示范工厂',
    industry: '鞋履制造',
    memberCount: 128,
    inviteCode: 'HS-DEMO-8842',
    roles: ['oa', 'finance', 'mes', 'admin'],
  },
  {
    id: 'ent-partner',
    name: '伙伴代工联营',
    industry: '代工联营',
    memberCount: 46,
    inviteCode: 'PT-JOIN-2201',
    roles: ['oa', 'mes'],
  },
]

export const SEED_ROLE_TASKS: RoleTask[] = [
  {
    id: 'rt1',
    lane: 'oa',
    title: '用章审批 · 合同盖章',
    status: 'todo',
    system: 'OA',
  },
  {
    id: 'rt2',
    lane: 'oa',
    title: '会议室预定冲突调解',
    status: 'doing',
    system: 'OA',
  },
  {
    id: 'rt3',
    lane: 'finance',
    title: '报销单 RF-019 复核',
    status: 'todo',
    system: '财务',
  },
  {
    id: 'rt4',
    lane: 'finance',
    title: '供应商对账差异清单',
    status: 'doing',
    system: '财务',
  },
  {
    id: 'rt5',
    lane: 'mes',
    title: 'WO-8842 延误处置',
    status: 'todo',
    system: 'MES',
  },
  {
    id: 'rt6',
    lane: 'mes',
    title: '线体 B 首件确认',
    status: 'done',
    system: 'MES',
  },
  {
    id: 'rt7',
    lane: 'admin',
    title: '企业码邀请 · 本周 3 人待入',
    status: 'todo',
    system: '企业管理',
  },
]

export const LANE_LABEL: Record<string, string> = {
  oa: 'OA 行政',
  finance: '财务',
  mes: 'MES 制造',
  admin: '企业管理',
  hr: '人事',
  general: '通用',
}
