/**
 * 产品宏观版图真源 — 完整体系配置
 * 作用：宏观必须一眼看到：服务端在哪、几个 Agent 落在哪、桌面/App 关系与特点、如何组成完整系统
 * 上游：项目板块与Agent阵容.md
 * 下游：总览结构图 · 端/应用/功能下钻
 *
 * 交互铁律：点块 = 进入下钻页，绝不打开「节点属性」表单。
 */

/** 部署节点：东西物理上/逻辑上落在哪 */
export type DeployNode = 'server' | 'desktop' | 'app'

export interface AgentSeat {
  id: string
  name: string
  /** 落在哪个节点 */
  node: DeployNode
  /** 是不是对话 Agent（内核不是） */
  isAgent: boolean
  /** 对外是否露脸 */
  face: 'internal' | 'user-window' | 'system'
  role: string
  notDoes: string
  /** 下钻：归属哪一端 / 哪个应用 */
  pillarId: PillarId
  appId: string
  featureId?: string
}

export interface ClientSurface {
  id: 'desktop' | 'app'
  label: string
  node: DeployNode
  role: string
  traits: string[]
  can: string[]
  cannot: string[]
  relationToOther: string
}

export interface ServerBlock {
  id: string
  label: string
  role: string
  hosts: string[]
  pillarId: PillarId
  appId: string
}

/** 宏观完整配置（总览第一屏真源） */
export const SYSTEM_BLUEPRINT = {
  title: 'Ax Buddy · 当前版 v1',
  oneLiner:
    '服务端：业务克隆 Agent（单|批肢解）· 功能关联系数算法 Agent（单|批·历史重算）· 管理策略引导落地。',
  composition: [
    'Agent 只有 2 个：业务克隆 + 功能关联系数算法（单/批是规模，不是多 Agent）',
    '关联系数每次：本次清单 + 历史关联分 → 重算落库',
    '管理策略：配置建议 · 引导落地；本期不做接待/拼装/执行/写账主链',
  ],
} as const

/** 服务端在哪、里面有什么 */
export const SERVER_NODE: {
  where: string
  meaning: string
  blocks: ServerBlock[]
} = {
  where: '服务端进程：2 Agent + 管理策略 API',
  meaning: '业务克隆 → 关联系数（含历史重算）→ 变更时建议配置并引导落地。',
  blocks: [
    {
      id: 'dissect',
      label: '业务克隆 Agent',
      role: '肢解目标系统 · 单件|批量 · 产出可复制功能块清单',
      hosts: ['业务克隆 Agent'],
      pillarId: 'agent',
      appId: 'factory-agents',
    },
    {
      id: 'affinity',
      label: '功能关联系数算法 Agent',
      role: '单|批 · 本次清单+历史分重算 · 支撑配置建议',
      hosts: ['功能关联系数算法 Agent'],
      pillarId: 'agent',
      appId: 'factory-agents',
    },
    {
      id: 'policy',
      label: '管理策略',
      role: '配置建议 · 引导落地（落库含在产物里）',
      hosts: ['配置建议', '引导落地'],
      pillarId: 'server',
      appId: 'admin-console',
    },
  ],
}

/**
 * Agent 阵容 · 当前版 v1：业务克隆 + 功能关联系数算法
 * 禁止把接待/拼装/执行/内核当本期阵容
 */
export const AGENT_ROSTER: AgentSeat[] = [
  {
    id: 'dissect',
    name: '业务克隆 Agent',
    node: 'server',
    isAgent: true,
    face: 'internal',
    role: '功能复制：肢解目标系统 → 功能块清单（单件|批量；方式可多样）',
    notDoes: '不算关联系数、不直接跟客户聊变更落地',
    pillarId: 'agent',
    appId: 'factory-agents',
    featureId: 'dissect',
  },
  {
    id: 'affinity',
    name: '功能关联系数算法 Agent',
    node: 'server',
    isAgent: true,
    face: 'internal',
    role: '模块关联比例分：单|批；每次结合历史关联分重算后落库',
    notDoes: '不肢解系统、不替客户点确认',
    pillarId: 'agent',
    appId: 'factory-agents',
    featureId: 'affinity',
  },
]

/** 客户端：桌面 vs App 关系与特点 */
export const CLIENT_SURFACES: ClientSurface[] = [
  {
    id: 'desktop',
    label: '桌面端 Ax Buddy PC',
    node: 'desktop',
    role: '完整终端 · 主战场',
    traits: ['长会话', '可离人跑重任务', '企业拼装 + IAM', '免费办公底座'],
    can: ['开通付费技能', '企业拼装', '发起 heavy TaskJob', '完整确认面', '厂务 Agent 主窗口'],
    cannot: ['绕过货架调半成品', '直写账本'],
    relationToOther: '产生 Progress / ResultRef，供 App 订阅与取同一结果',
  },
  {
    id: 'app',
    label: 'App 端',
    node: 'app',
    role: '阉割触点 · 路上用',
    traits: ['轻量', '同一账号', '只读结果优先', '端标签裁剪能力'],
    can: ['订阅进度', '打开同一 ResultRef', '轻批/轻确认（策略允许时）'],
    cannot: ['发起重任务', '企业拼装主流程', '隐藏入口绕过端标签'],
    relationToOther: '不另起业务真相；重活回桌面；与桌面共享账号与结果引用',
  },
]

/** 宏观衔接（结构边） */
export const STRUCTURE_EDGES: {
  id: string
  from: string
  to: string
  label: string
  forbidden?: boolean
}[] = [
  { id: 'E1', from: '技能工厂', to: '管理端货架', label: 'Skill · Affinity 送审冻' },
  { id: 'E2', from: '管理端货架', to: '桌面端', label: 'Catalog 可见可开' },
  { id: 'E3', from: '管理端货架', to: 'App 端', label: 'Catalog + 端标签裁剪' },
  { id: 'E4', from: '桌面端', to: '运行时三角色', label: '意图进厂务窗口' },
  { id: 'E5', from: '运行时三角色', to: '治理内核', label: '确认后唯一写' },
  { id: 'E6', from: '桌面端', to: 'App 端', label: 'Progress · ResultRef 同步' },
  { id: 'E∅', from: 'App 端', to: '运行时三角色', label: 'Create heavy → 拒绝', forbidden: true },
]

// ——— 下钻内容（端 → 应用 → 功能）———

export type PillarId = 'agent' | 'server' | 'client'

export interface Feature {
  id: string
  title: string
  problem: string
  handles: string
  how: string
  output: string
  notDoes: string
}

export interface SubApp {
  id: string
  title: string
  solves: string
  audience: string
  features: Feature[]
}

export interface Pillar {
  id: PillarId
  ord: string
  label: string
  mission: string
  solves: string
  ifMissing: string
  delivers: string[]
  apps: SubApp[]
}

export const PILLARS: Pillar[] = [
  {
    id: 'agent',
    ord: 'A',
    label: 'Agent 体系（当前版 v1）',
    mission: '业务克隆肢解目标系统 · 功能关联系数算法算比例分（含历史重算）· 支撑变更配置建议。',
    solves: '目标系统如何快复制；模块关联怎么算准；客户变更时如何建议配置。',
    ifMissing: '无功能块清单与关联分，无法复制与建议落地。',
    delivers: ['功能块清单', '模块关联分', '配置建议（经管理策略）'],
    apps: [
      {
        id: 'factory-agents',
        title: '两个 Agent（落点：服务端）',
        solves: '业务克隆 + 关联系数算法',
        audience: '内部 / 配置引导',
        features: [
          {
            id: 'dissect',
            title: '业务克隆 Agent',
            problem: '目标系统功能无法被快速拆成可复制单元',
            handles: '目标系统说明 / 模块结构（单件|批量；肢解方式可多样）',
            how: '肢解 → 功能块清单',
            output: '功能块清单',
            notDoes: '不算关联系数、不替客户点确认',
          },
          {
            id: 'affinity',
            title: '功能关联系数算法 Agent',
            problem: '模块关联比例不准、变更建议不合理',
            handles: '功能块清单（本次）+ 历史模块关联分（必读）',
            how: '单|批计算 → 结合历史重算 → 落库新版本',
            output: '模块关联分',
            notDoes: '不肢解系统、不替客户点确认',
          },
        ],
      },
    ],
  },
  {
    id: 'server',
    ord: 'S',
    label: '服务端体系',
    mission: '审冻上架 + 唯一写账——闸门与账本。',
    solves: '谁决定技能能卖；谁保证不能乱写生产账。',
    ifMissing: '半成品上客户端，或 Agent 直写不可审计。',
    delivers: ['Catalog', '租户策略', '账本记录', '审计事件'],
    apps: [
      {
        id: 'admin-console',
        title: '管理端（落点：服务端）',
        solves: '技能工厂控制台，不是第二套 MES',
        audience: '内部运营 · 客户管理员（薄）',
        features: [
          {
            id: 'workshop',
            title: '肢解工场',
            problem: '草案无人裁定',
            handles: '草稿技能卡',
            how: '丢弃/并入/立新 → 送匹配',
            output: '可匹配队列',
            notDoes: '不上架半成品',
          },
          {
            id: 'match-desk',
            title: '匹配台',
            problem: '关联图无人审',
            handles: 'Affinity 草案',
            how: '调阈值 · 冲突禁上架',
            output: '可冻结图',
            notDoes: '不现场开通',
          },
          {
            id: 'shelf',
            title: '货架',
            problem: '客户端不知能开什么',
            handles: '可售技能/组合',
            how: 'freeze · 定价 · 端标签 · 发布',
            output: 'Catalog',
            notDoes: '不做 ERP 模块树',
          },
          {
            id: 'probe',
            title: '探针',
            problem: '上架前命中是否离谱',
            handles: '标准意图句',
            how: '跑命中 · 打回',
            output: '探针报告',
            notDoes: '不生产写',
          },
          {
            id: 'tenant-thin',
            title: '租户台',
            problem: '客户只需开通与确认权',
            handles: '租户开通/确认人',
            how: '开通清单 · 确认权 · 账单',
            output: '租户开通集',
            notDoes: '不配流程树',
          },
        ],
      },
      {
        id: 'kernel',
        title: '治理内核（落点：服务端 · 非 Agent）',
        solves: '确认后唯一写',
        audience: '系统自身',
        features: [
          {
            id: 'gate',
            title: '确认门禁',
            problem: '无人点头就写',
            handles: '确认请求',
            how: '校验确认人',
            output: '已确认票据',
            notDoes: '不做聊天决策',
          },
          {
            id: 'write',
            title: '唯一写路径',
            problem: '多入口写账',
            handles: '已确认计划',
            how: 'execution + 审计',
            output: '账本 · 审计',
            notDoes: '不接受直写',
          },
          {
            id: 'compensate',
            title: '撤回/补偿',
            problem: '写错要有痕冲正',
            handles: '已写 + 补偿定义',
            how: '再确认 → 冲正',
            output: '冲正记录',
            notDoes: '不静默删改',
          },
          {
            id: 'reconcile',
            title: '对账',
            problem: '内外要对齐',
            handles: '账本与外部窗',
            how: '比对差异',
            output: '对账报告',
            notDoes: '不绕过治理改外系统',
          },
        ],
      },
    ],
  },
  {
    id: 'client',
    ord: 'C',
    label: '应用端体系',
    mission: '桌面完整、App 阉割——人的脸与触点。',
    solves: '同一账号 PC 办重活、手机看结果/轻批。',
    ifMissing: '无人用入口，或手机乱发重任务。',
    delivers: ['TaskJob', '部署回写', '确认', '轻确认', '结果只读'],
    apps: [
      {
        id: 'desktop',
        title: '桌面端（完整）',
        solves: '办公→开通→拼装→重任务',
        audience: '个人 / 企管 / 骨干',
        features: [
          {
            id: 'office',
            title: '免费办公层',
            problem: '无低门槛入口',
            handles: '文档协作',
            how: 'WorkBuddy 式底座',
            output: '办公产物',
            notDoes: '不绕过确认写账',
          },
          {
            id: 'subscribe',
            title: '技能开通',
            problem: '如何获得付费能力',
            handles: 'Catalog',
            how: '浏览→推荐→确认开通',
            output: '已开通集',
            notDoes: '不开半成品',
          },
          {
            id: 'enterprise',
            title: '企业拼装+IAM',
            problem: '要一组能力并指定确认人',
            handles: '形态+Affinity+Catalog',
            how: '提案→确认→部署回写',
            output: '部署集·IAM',
            notDoes: '不发明货架外块',
          },
          {
            id: 'heavy',
            title: '重任务工作台',
            problem: '长会话重活只在 PC',
            handles: '已开通技能意图',
            how: '接待→执行→确认→跟踪',
            output: 'TaskJob(heavy,pc)',
            notDoes: '未开通不可执行',
          },
        ],
      },
      {
        id: 'app',
        title: 'App 端（阉割）',
        solves: '路上留痕/取结果/轻批',
        audience: '同一账号移动场景',
        features: [
          {
            id: 'follow',
            title: '进度订阅',
            problem: '不在 PC 旁也要知道进度',
            handles: 'Progress',
            how: '按 Job/ResultRef 订阅',
            output: '进度可见',
            notDoes: '不创建 heavy',
          },
          {
            id: 'result',
            title: '取同一结果',
            problem: '手机与 PC 同一真相',
            handles: 'ResultRef',
            how: '打开同一产物',
            output: '只读结果',
            notDoes: '不生成第二账本',
          },
          {
            id: 'light',
            title: '轻任务/轻批',
            problem: '部分确认可在手机',
            handles: 'app-ok 确认',
            how: '轻 Confirm',
            output: '轻 Confirm',
            notDoes: '不发重任务',
          },
          {
            id: 'forbid',
            title: '禁止重发起',
            problem: '手机误发重任务',
            handles: 'Create heavy',
            how: '端策略拦截',
            output: '拒绝事件',
            notDoes: '无隐藏绕过',
          },
        ],
      },
    ],
  },
]

export function pillarById(id: string): Pillar | undefined {
  return PILLARS.find((p) => p.id === id)
}

export function appById(pillarId: string, appId: string): SubApp | undefined {
  return pillarById(pillarId)?.apps.find((a) => a.id === appId)
}

export function featureById(pillarId: string, appId: string, featureId: string): Feature | undefined {
  return appById(pillarId, appId)?.features.find((f) => f.id === featureId)
}

export function nodeLabel(n: DeployNode): string {
  if (n === 'server') return '服务端'
  if (n === 'desktop') return '桌面端'
  return 'App 端'
}
