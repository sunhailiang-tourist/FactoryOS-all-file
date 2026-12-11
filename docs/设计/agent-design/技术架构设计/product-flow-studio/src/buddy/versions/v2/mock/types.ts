/**
 * Buddy 第二版 Mock 类型 — AI First · IM 协同 · 无 ERP 菜单
 */
import type { CollabSuggest } from './im/types'
/** 演示身份：仅普通 / 企业两档（超级管理员是组织角色，不是身份） */
export type AccountKind = 'personal' | 'enterprise'

/** 企业组织角色：观测视野 + 是否可进企业管理（与岗位包正交） */
export type OrgRole = 'employee' | 'dept_lead' | 'executive' | 'super_admin'

/** 岗位/职能包：决定 SOP 快捷与默认可调策略 */
export type JobPack = 'general' | 'admin_oa' | 'finance' | 'workshop' | 'warehouse'

/** 侧栏主导航（对齐 WorkBuddy 心智） */
export type SideNavKey =
  | 'assistant'
  | 'im'
  | 'observe'
  | 'project'
  | 'experts'
  | 'schedule'
  | 'library'
  | 'more'

/** 手机端底栏 / 抽屉页（与 PC 共用 store，可双向同步） */
export type MobileTab =
  | 'chat'
  | 'im'
  | 'observe'
  | 'experts'
  | 'library'
  | 'project'
  | 'mine'

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant' | 'system'
  /** 展示/检索用正文；语音为转写，图片为说明 */
  text: string
  at: number
  /** 多模态：默认 text */
  modality?: 'text' | 'voice' | 'image'
  /** 语音时长（秒） */
  voiceSec?: number
  /** 图片预览（data URL 或静态 mock） */
  imageUrl?: string
  /** 图片来源：拍照 / 相册 */
  imageSource?: 'camera' | 'album'
  /** AI 诊不断 → 建议发起沟通（IM 主路径） */
  collabSuggest?: CollabSuggest
}

export interface Thread {
  id: string
  title: string
  updatedAt: number
  messages: ChatMessage[]
  /**
   * 岗位包域隔离（硬边界）：仓储 / 车间 / 财务 / 行政 / 通用 互不可见
   * 切换岗位包 = 切换系统宇宙（会话 · 工作记录 · SOP）
   */
  jobPack: JobPack
}

export interface SopChip {
  id: string
  label: string
  /** 注入对话的意图模板 */
  intent: string
}

export interface AssetItem {
  id: string
  title: string
  kind: 'project' | 'knowledge' | 'skill'
  /** 资产亦按岗位包隔离 */
  jobPack: JobPack
}

export type AdminTab =
  | 'org'
  | 'roles'
  | 'agents'
  | 'im'
  | 'biz-config'
  | 'vendor'

export type BizConfigPhase =
  | 'idle'
  | 'recommend'
  | 'configure'
  | 'trial'
  | 'confirm'
  | 'synced'
  | 'vendor'

export interface VendorTicket {
  id: string
  title: string
  status: 'submitted' | 'in_dev' | 'pushed'
  at: number
}

/** 主内容区：会话 · 沟通 IM · 工作观测 · 资产/占位 */
export type MainPane = 'chat' | 'im' | 'observe' | 'placeholder'

export type { CollabSuggest }

/** 观测视野：同一任务池的组织切片 */
export type ObserveScope = 'self' | 'dept' | 'company'

/** 日期范围：今日摘要 vs 历史回看 */
export type DateRangePreset = 'today' | '7d' | '30d' | 'all' | 'custom'

/** 任务生命周期（设计阶段六态，不做 Shadow 拆分） */
export type TaskStatus =
  | 'running'
  | 'waiting_user'
  | 'waiting_approval'
  | 'done'
  | 'failed'
  | 'cancelled'

export interface TaskApproval {
  /** 当前审批人 */
  who: string
  /** 规则简述 */
  rule: string
  /** 进入审批时间 */
  since: number
}

/** Agent 任务实例 — 人观测的主键；单据号仅挂 resultRefs */
export interface TaskInstance {
  id: string
  title: string
  intent: string
  status: TaskStatus
  initiator: string
  assigneeRole: JobPack
  dept: string
  approval?: TaskApproval
  sessionId: string
  /** 账本引用（假单号），列表仍以任务为主 */
  resultRefs?: string[]
  evidence: string
  updatedAt: number
  /**
   * 加号「工作记录」拉起时的叙事（起因/过程/当事人/时间点）
   * 缺省时由 store 用 evidence · approval 拼装
   */
  storyBrief?: {
    origin: string
    process: string[]
    parties: string[]
    timestamps: string[]
    outcome?: string
  }
}
