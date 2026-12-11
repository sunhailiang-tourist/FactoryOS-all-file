/**
 * Ax Buddy Mock 类型
 * 作用：桌面端演示数据契约（无后端）
 */

export type BuddyMode = 'personal' | 'enterprise'
export type RoleLane = 'oa' | 'finance' | 'mes' | 'admin'
export type NavPane =
  | 'home'
  | 'agents'
  | 'im'
  | 'org'
  | 'roles'
  | 'admin'

export interface OfficeAgent {
  id: string
  name: string
  tagline: string
  domain: 'oa' | 'finance' | 'mes' | 'hr' | 'general'
  status: 'idle' | 'running' | 'needs_confirm'
  lastHint: string
}

export interface ChatTurn {
  id: string
  role: 'user' | 'agent' | 'system'
  text: string
  at: string
  /** 需人确认的动作卡 */
  confirm?: { label: string; done?: boolean }
}

export interface OrgNode {
  id: string
  name: string
  title?: string
  children?: OrgNode[]
}

export interface ImThread {
  id: string
  title: string
  kind: 'direct' | 'group'
  unread: number
  preview: string
  messages: ChatTurn[]
}

export interface Enterprise {
  id: string
  name: string
  industry: string
  memberCount: number
  /** Mock 企业码 / 邀请码 */
  inviteCode: string
  roles: RoleLane[]
}

export interface RoleTask {
  id: string
  lane: RoleLane
  title: string
  status: 'todo' | 'doing' | 'done'
  system: string
}

export interface BuddyToast {
  id: string
  text: string
}
