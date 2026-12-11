/**
 * Buddy v2 · 助理↔IM 桥接（避免 store 循环依赖）
 * 关键节点摘要、回到助理、带核心信息问助理、事项状态回写，均经此钩子
 */
export interface ImSyncPayload {
  convId: string
  convTitle: string
  matterId: string
  matterTitle: string
  assistantThreadId: string
  /** 关键节点动作 */
  action: string
  /** AI 凝练概要：何事 · 怎么做 · 结论/缺口 */
  brief: string
  ts: number
  /** 回助理时高亮的诊断消息 */
  originAssistantMsgId?: string
  originCaptureMsgId?: string
  originLocator?: string
}

export interface ImAskPayload extends ImSyncPayload {
  /** 人主动带回时的提问意图 */
  askIntent: string
}

/** 工作记录快照（IM 回写预览用） */
export interface MatterSnapshot {
  matterId: string
  title: string
  status: string
  statusLabel: string
  evidence: string
}

export interface MatterRewritePatch {
  status: string
  evidence: string
  /** 可选：覆盖 story 结局 */
  outcome?: string
}

type BridgeHooks = {
  ingestAutoSync: (p: ImSyncPayload) => void
  openAssistantOnly: (threadId: string, originMsgId?: string) => void
  openAssistantWithBrief: (p: ImAskPayload) => void
  getMatterSnapshot: (matterId: string) => MatterSnapshot | null
  applyMatterRewrite: (matterId: string, patch: MatterRewritePatch) => boolean
  applyMatterDone: (matterId: string, evidence: string) => boolean
  /** 建群后把工作记录标题改成群名 */
  alignMatterTitle: (matterId: string, title: string) => boolean
}

let hooks: BridgeHooks | null = null

export function registerImAssistantBridge(h: BridgeHooks) {
  hooks = h
}

export function bridgeAutoSync(p: ImSyncPayload) {
  hooks?.ingestAutoSync(p)
}

export function bridgeOpenAssistantOnly(threadId: string, originMsgId?: string) {
  hooks?.openAssistantOnly(threadId, originMsgId)
}

export function bridgeOpenAssistantWithBrief(p: ImAskPayload) {
  hooks?.openAssistantWithBrief(p)
}

export function bridgeGetMatterSnapshot(matterId: string): MatterSnapshot | null {
  return hooks?.getMatterSnapshot(matterId) ?? null
}

export function bridgeApplyMatterRewrite(matterId: string, patch: MatterRewritePatch): boolean {
  return hooks?.applyMatterRewrite(matterId, patch) ?? false
}

export function bridgeApplyMatterDone(matterId: string, evidence: string): boolean {
  return hooks?.applyMatterDone(matterId, evidence) ?? false
}

export function bridgeAlignMatterTitle(matterId: string, title: string): boolean {
  return hooks?.alignMatterTitle?.(matterId, title) ?? false
}
