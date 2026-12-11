/**
 * 跨模块端口契约 — 联动演示的唯一真源
 * 作用：定义模块对外输出/输入，避免联动页手写漂移
 * 上游：MODULE-ARCHITECTURE.md
 * 下游：integrate 图 · 各模块 closedCheck
 */
export type ModuleId = 'agents' | 'admin' | 'desktop' | 'app' | 'integrate'

export interface PortContract {
  /** 联线 ID */
  id: string
  /** 从哪一模块 */
  from: Exclude<ModuleId, 'integrate'>
  /** 到哪一模块 */
  to: Exclude<ModuleId, 'integrate'>
  /** 载荷名 */
  payload: string
  /** 业务说明 */
  meaning: string
  /** 禁止边 */
  forbidden?: boolean
}

/** 跨模块联动边（演示合在一起时必须看见） */
export const LINK_PORTS: PortContract[] = [
  {
    id: 'L1',
    from: 'agents',
    to: 'admin',
    payload: 'SkillArtifact · Affinity',
    meaning: '肢解/算法产物交给管理端上架',
  },
  {
    id: 'L2a',
    from: 'admin',
    to: 'desktop',
    payload: 'Catalog',
    meaning: '冻结货架对桌面可见（试用/付费/拼装池）',
  },
  {
    id: 'L2b',
    from: 'admin',
    to: 'app',
    payload: 'Catalog · 端标签',
    meaning: 'App 只看到允许的能力；重任务无发起入口',
  },
  {
    id: 'L3',
    from: 'desktop',
    to: 'admin',
    payload: '租户部署集',
    meaning: '企业拼装确认后回写已开通技能',
  },
  {
    id: 'L3r',
    from: 'admin',
    to: 'desktop',
    payload: 'Affinity 只读',
    meaning: '拼装推荐读冻结关联图，不发明新块',
  },
  {
    id: 'L4',
    from: 'desktop',
    to: 'agents',
    payload: 'TaskJob(heavy,pc)',
    meaning: '重任务交给运行时/内核执行编排',
  },
  {
    id: 'L5',
    from: 'agents',
    to: 'app',
    payload: 'Progress · ResultRef',
    meaning: '进度与同一份产物同步到手机',
  },
  {
    id: 'L∅',
    from: 'app',
    to: 'agents',
    payload: 'Create heavy',
    meaning: 'App 发起重任务 → 运行时拒绝',
    forbidden: true,
  },
]

export interface ModuleMeta {
  id: ModuleId
  label: string
  short: string
  /** 谁用 */
  audience: string
  /** 本模块闭环在证明什么 */
  intent: string
  /** 闭环验收 */
  closedCheck: string
  /** 对外输出（摘要） */
  exports: string
  /** 对外输入（摘要） */
  imports: string
}

export const MODULES: ModuleMeta[] = [
  {
    id: 'agents',
    label: 'Agent 阵容',
    short: '1',
    audience: '内部工厂 + 运行时',
    intent: '肢解/算法/接待·拼装·执行如何协作，且写账不直写',
    closedCheck: '原料→技能卡→关联图；意图→计划→确认→内核写账',
    exports: 'SkillArtifact · Affinity · Progress/ResultRef',
    imports: '原料 · Catalog · 租户部署集 · TaskJob',
  },
  {
    id: 'admin',
    label: '管理端',
    short: '2',
    audience: '内部运营',
    intent: '功能块管理策略：上架、试用、定价、人审冻结',
    closedCheck: 'Skill/Affinity 入库→策略→Freeze→Catalog 发布→探针可打回',
    exports: 'Catalog · 端能力标签 · Affinity只读',
    imports: 'SkillArtifact · Affinity · 租户部署回写',
  },
  {
    id: 'desktop',
    label: '桌面端',
    short: '3',
    audience: '个人 / 企业管理员 / 业务骨干',
    intent: 'WorkBuddy 完整终端：办公→开通→企业拼装→重任务',
    closedCheck: '免费办公→SOP开通→企业拼装/IAM→重任务可发可走',
    exports: 'TaskJob · 租户部署回写',
    imports: 'Catalog · Affinity',
  },
  {
    id: 'app',
    label: 'App 端',
    short: '4',
    audience: '同一账号在路上',
    intent: '阉割面：留痕、取结果、轻任务；不可发起重任务',
    closedCheck: '进度订阅→取同一 ResultRef→轻批；Create heavy 拒绝',
    exports: '轻 Confirm',
    imports: 'Progress · ResultRef · 端标签',
  },
  {
    id: 'integrate',
    label: '联动演示',
    short: '合',
    audience: '评审 / 演示',
    intent: '四模块合在一起：端口联线 + 禁止边，走通黄金路径',
    closedCheck: 'L1→L2→L3→L4→L5 通；L∅ 拒绝边显式',
    exports: '—',
    imports: '消费各模块端口契约',
  },
]
