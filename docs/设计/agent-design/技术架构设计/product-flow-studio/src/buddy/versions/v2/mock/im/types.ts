/**
 * Buddy v2 IM 类型 — AI First 协同 · 行政档案 · 行程/异常 · 助理双向感知
 */
import type { JobPack } from '../types'

export type ImConvKind = 'dm' | 'group'

/**
 * 会话三分法（标签与能力的真源）：
 * - ai_push：助理 AI 建议发起 · 一律群 · AI 主持推动事项
 * - normal_group：人主动建群 · 普通沟通
 * - dm：私人一对一 · 无事项 lifecycle
 */
export type ImConvCategory = 'ai_push' | 'normal_group' | 'dm'

export type ImMsgKind =
  | 'text'
  | 'image'
  | 'file'
  | 'task_card'
  /** S2 · 产线/质量异常 Andon 卡 */
  | 'andon_card'
  /** S2 · 转派接应卡（待对方接受/拒绝） */
  | 'andon_offer'
  | 'system'
  | 'ai_open'
  | 'chat_record'
  /** 1v1 语音通话 · AI 摘要卡（可选择是否保留） */
  | 'voice_call_summary'
  /** S5 · AI 建议办结（兼容旧种子） */
  | 'close_suggest'
  /** S5′ · 事结后解散预告（冷静期） */
  | 'dissolve_notice'

/** 事项在协同侧的结局 */
/**
 * 事项生命周期
 * - open：推进中
 * - timeout_abnormal：**协同侧醒目警告**（全员可见卡点/超时态）+ **行政侧过程存档**（锁事·锁人·锁问题·锁卡点，供统计/奖罚）
 *   → 两层并存：界面警告不弱化；存档不掐断执行（催办/补材料/回写/办结仍可）
 * - settling：已清算 · 解散冷静期（真正开始收尾）
 * - closed：已解散/终局
 */
export type MatterLifecycle = 'open' | 'settling' | 'closed' | 'timeout_abnormal'

/** 解散方式（档案可审计） */
export type DissolveMode = 'auto' | 'manual'

export type ArchiveAction =
  | '补材料'
  | '催办'
  | '归档'
  | '提审'
  | '建群'
  | '解散群'
  | '短信催办'
  | '语音外呼'
  | '自动提醒'
  | '结论回写'
  | '转发'
  | '办结'
  | '超时异常'
  | '同步助理'
  | '解散预告'
  | '认领'
  | '转派申请'
  | '接受转派'
  | '拒绝转派'
  | '现场确认'
  | '现场异常'
  | '补超时理由'
  | 'Andon升级'

export type ArchiveChannel = 'im' | 'sms' | 'voice' | 'system' | 'assistant'

/** 行程记录级别：普通办结 vs 行政异常 */
export type JourneyLevel = 'normal' | 'abnormal'

/**
 * 事件档案 · 制造业/行政一眼标签（列表用）
 * 以事项 matter 为真源聚合，非动作流水
 */
export type MatterCaseType =
  | '审批卡点'
  | '产线异常'
  | '出库协同'
  | '退货异常'
  | '汇报质疑'
  | '直查直追'
  | '事项协同'

export type MatterCaseStatus = '进行中' | '已办结' | '超时异常'

/** 事件档案列表行 / 详情真源（由行程+动作档案+会话聚合） */
export interface MatterCase {
  matterId: string
  matterTitle: string
  /** 事件类型 · 制造/行政检索标签 */
  caseType: MatterCaseType
  /** 当前状态 */
  status: MatterCaseStatus
  /** 卡点摘要（一眼） */
  bottleneck: string
  bottleneckTags: string[]
  stakeholders: string[]
  jobPack: JobPack
  jobPackLabel: string
  convId?: string
  convTitle?: string
  /** 工作记录原名（与群名不同时作副行） */
  workRecordTitle?: string
  startedAt: number
  updatedAt: number
  closedAt?: number
  problem: string
  conclusion: string
  processBrief: string
  evidenceRef?: string
  /** 助理线程 ID（AI 推动事项必有） */
  assistantThreadId?: string
  /** 入诊消息 */
  originCaptureMsgId?: string
  /** 诊断消息 */
  originAssistantMsgId?: string
  /** 人读定位串 */
  originLocator?: string
  /** 该事项下动作条数（奖罚依据） */
  actionCount: number
  /** 是否行政异常挂账 */
  abnormal: boolean
  /** 办结方式 */
  settleMode?: DissolveMode
  /** 办结操作人（人工时必有） */
  settledByName?: string
  dissolveMode?: DissolveMode
  dissolvedByName?: string
}

/** 管理端模拟：只打当前打开的事件详情，不跨群猎取 */
export interface AdminEventSimAction {
  /** 当前详情是否允许该模拟 */
  ok: boolean
  /** 按钮旁说明：对象或不可点原因 */
  hint: string
}

export interface AdminEventSim {
  /** 是否已打开事件详情 */
  hasDetail: boolean
  matterId?: string
  /** 事项标题 · 业务关联：档案抬头 */
  matterTitle: string
  /** 问题摘要 */
  problem: string
  convId?: string
  convTitle: string
  /** 当前节点（待认领 / 待接应人 / 冷静期等） */
  node: string
  escalate: AdminEventSimAction
  reassignTimeout: AdminEventSimAction
  dissolveDue: AdminEventSimAction
  /** S4 · 模拟未定责超时（非 Andon；内部 markTimeoutAbnormal） */
  traceTimeout: AdminEventSimAction
}

export interface ImContact {
  id: string
  name: string
  dept: string
  title: string
  jobPack: JobPack
}

export interface ImMember {
  contactId: string
  nickname?: string
  role: 'owner' | 'admin' | 'member'
}

export interface ImRecordLine {
  /** 说话人显示名（一眼区分角色） */
  fromName: string
  fromId: string
  kind: ImMsgKind
  /** 一行预览文案 */
  text: string
  imageUrl?: string
  fileName?: string
  matterTitle?: string
}

/** 钉钉式已读回执一行 */
export interface ImReadReceipt {
  contactId: string
  at: number
}

export interface ImMessage {
  id: string
  convId: string
  kind: ImMsgKind
  fromId: string
  text: string
  at: number
  matterId?: string
  matterTitle?: string
  matterStatus?: string
  mentionIds?: string[]
  /**
   * 已读名单（钉钉式）· 打开会话阅读后写入
   * 发送者发出时默认含自己
   */
  readBy?: ImReadReceipt[]
  crossDomainWarn?: boolean
  imageUrl?: string
  fileName?: string
  fileSize?: string
  fileExt?: string
  forwarded?: boolean
  /** 合并转发包内条数 */
  recordCount?: number
  /** 来源会话名 */
  recordFrom?: string
  /**
   * 微信式合并转发：包内逐条（角色名 + 内容），聊天流只显示这一张卡，不铺开
   */
  recordItems?: ImRecordLine[]
  /** 1v1 语音通话摘要 */
  callSummary?: VoiceCallSummary
  /** S2 · 转派接应 */
  reassignOffer?: AndonReassignOffer
  /** S2 · 异常 Andon 卡载荷 */
  andon?: AndonCardState
}

/** S2 · 异常卡：线体 / 缺陷 / 建议动作 / 认领与时效 */
export interface AndonCardState {
  line: string
  defect: string
  suggestedAction: string
  ownerId?: string
  ownerName?: string
  claimedAt?: number
  confirmedAt?: number
  confirmNote?: string
  /** matched = 情况属实 · scene_abnormal = 现场另有异常（须图/视频） */
  confirmKind?: 'matched' | 'scene_abnormal'
  confirmMedia?: AndonConfirmMedia[]
  /** 未认领超过此时刻 → 可升级 */
  claimDueAt: number
  escalated?: boolean
  escalateToId?: string
  escalateToName?: string
  /** 进行中的转派：对方未接受前责任不转移 */
  pendingOffer?: AndonReassignOffer
  /** 转派超时后主持重发了新卡 · 本张仅留证，不可再点 */
  superseded?: boolean
}

export interface AndonConfirmMedia {
  kind: 'image' | 'video'
  url: string
  name: string
}

/** S2 · 转派提名（须接应人确认后才改责任人） */
export interface AndonReassignOffer {
  id: string
  fromId: string
  fromName: string
  toId: string
  toName: string
  requestedAt: number
  /** 接应截止 */
  dueAt: number
  /** AI 是否刚把对方拉进本群 */
  pulledIn?: boolean
  /** 临近超时已发短信 */
  smsAt?: number
  /** 超时已外呼 */
  voiceAt?: number
  /** 接应超时 · 本轮作废，不再接受 */
  timedOut?: boolean
  /** 超时未接后补的行政说明（不恢复接应） */
  timeoutNote?: string
  timeoutNoteAt?: number
  /** 已发出的触达 */
  channels: Array<'im' | 'sms' | 'voice'>
  status: 'pending' | 'accepted' | 'rejected' | 'expired'
  rejectReason?: string
  decidedAt?: number
  msgId?: string
}

/** 通话实时转写一行 */
export interface VoiceCallLine {
  id: string
  fromId: string
  fromName: string
  text: string
  at: number
}

/** AI 通话摘要（挂断后生成 · 用户选择是否保留） */
export interface VoiceCallSummary {
  peerId: string
  peerName: string
  durationSec: number
  /** 关键点 */
  points: string[]
  /** 待办 / 结论 */
  todos: string[]
  /** 仍待用户确认是否保留 */
  pendingKeep: boolean
  /** 完整转写（可展开） */
  transcript: VoiceCallLine[]
}

/** 进行中的 1v1 语音通话 */
export type VoiceCallPhase = 'idle' | 'ringing' | 'connected' | 'wrapping'

export interface VoiceCallSession {
  convId: string
  peerId: string
  peerName: string
  phase: VoiceCallPhase
  startedAt: number
  connectedAt?: number
  elapsedSec: number
  lines: VoiceCallLine[]
  muted: boolean
  speakerOn: boolean
}

export interface ImConversation {
  id: string
  kind: ImConvKind
  /**
   * 会话类别 · 列表标签与功能门禁真源
   * ai_push 必须 kind=group 且含 Buddy AI 主持
   */
  category: ImConvCategory
  title: string
  memberIds: string[]
  members: ImMember[]
  messages: ImMessage[]
  updatedAt: number
  unread: number
  /**
   * AI 推动事件群被 @ 后，被 @ 人列表行隐隐闪红，直到其打开阅读清除
   * 存 contactId 列表（按当前 meId 判定是否对自己闪）
   */
  mentionAlertFor?: string[]
  matterId?: string
  matterTitle?: string
  jobPack?: JobPack
  dissolved?: boolean
  previewHint?: string
  /**
   * 由助理对话发起时绑定原线程；ai_push 必有
   */
  assistantThreadId?: string
  /** @deprecated 用 category==='ai_push'；保留兼容旧调用 */
  originFromAssistant?: boolean
  /**
   * 助理侧入诊消息（拍照/看板/单据）· AI 推动群回助理必须落到此条
   */
  originCaptureMsgId?: string
  /**
   * 助理侧诊断/建议协同消息 · 同步事件状态的问题定位锚点
   */
  originAssistantMsgId?: string
  /**
   * 人读定位：助理会话 · 入诊/诊断消息号 · 数据源 · 工作记录 · 协同群
   */
  originLocator?: string
  lifecycle?: MatterLifecycle
  /** 最近一次自动同步到助理的概要 */
  lastSyncBrief?: string
  lastSyncAt?: number
  /**
   * 最近有效交流时间 · 列表置顶真源（低频沉没）
   * 人说话 / 补材料等会刷新；纯系统句可不刷
   */
  lastActiveAt?: number
  /** 事结后进入解散冷静期 */
  dissolvePending?: boolean
  /** 预计自动解散时刻 */
  dissolveDueAt?: number
  /** 发出解散预告的时刻 */
  dissolveNoticeAt?: number
  /** 事结结论（冷静期展示） */
  settleConclusion?: string
  /**
   * S1 事项时间线（机读事件 · UI 投影）
   * 诊 → 建通道 → 催办 → 补材料 → 回写 → 办结
   */
  timeline?: MatterTimelineEvent[]
  /** bottleneck | andon | challenge | trace · 群内文案/回写默认口径 */
  flowScene?: 'bottleneck' | 'andon' | 'challenge' | 'trace'
}

/**
 * 企业可配 · 事结后解散冷静期
 * 默认 24h；期间有交流则从最后一次交流重计
 */
export interface ImDissolvePolicy {
  /** 冷静期小时数 */
  coolDownHours: number
  enabled: boolean
}

/** S2 · 异常卡未认领时效（企业可配） */
export interface ImAndonPolicy {
  /** 未认领超时小时数 */
  claimHours: number
  /** 转派接应时效（超时记异常；临近发短信/外呼） */
  reassignHours: number
  enabled: boolean
}

/** S1 · 事项协同时间线节点 */
export type MatterTimelineKind =
  | 'diagnose'
  | 'open_collab'
  | 'nudge'
  | 'evidence'
  | 'rewrite'
  | 'close'
  | 'claim'
  | 'reassign_ask'
  | 'reassign'
  | 'reassign_reject'
  | 'onsite'
  | 'escalate'
  | 'timeout_note'

export interface MatterTimelineEvent {
  id: string
  kind: MatterTimelineKind
  /** 展示文案 */
  label: string
  /** 执行者显示名 */
  actorName: string
  at: number
  brief?: string
  /** 点击进度时滚到的群消息 */
  msgId?: string
  /** warn=黄底! · error=红底? · 不填按节点推断 */
  tone?: 'warn' | 'error'
}

/** S5 · 回写字段变更一行（改前 → 改后） */
export interface RewriteFieldChange {
  field: string
  from: string
  to: string
}

/**
 * S5 · 回写确认层草稿
 * 人必须看见将改字段，才能确认写回工作记录
 */
export interface RewritePreviewDraft {
  convId: string
  matterId: string
  matterTitle: string
  /** AI 汇总结论草案（可编辑演示） */
  conclusion: string
  /** 将写入工作记录的证据摘要 */
  evidence: string
  changes: RewriteFieldChange[]
  fromStatusLabel: string
  toStatusLabel: string
}

/**
 * S5 · 办结确认层草稿
 * 确认后 = 归档 + 解散通道（不保留只读群）
 */
export interface CloseConfirmDraft {
  convId: string
  matterId: string
  matterTitle: string
  conclusion: string
  /** 群一定解散；单聊仅标记办结 */
  willDissolve: boolean
  source: 'suggest' | 'toolbar'
}

/** 行程记录 — 锁事锁人锁事件锁问题 */
export interface JourneyRecord {
  id: string
  matterId: string
  matterTitle: string
  convId: string
  convTitle: string
  assistantThreadId?: string
  level: JourneyLevel
  /** 何时 */
  startedAt: number
  closedAt?: number
  /** 锁人 */
  stakeholders: string[]
  /** 锁问题 */
  problem: string
  /** 过程摘要（列表短摘要；详情以动作时间线为准） */
  processBrief: string
  /** 结论 / 当前缺口 */
  conclusion: string
  /** 卡点标签 */
  bottleneckTags: string[]
  jobPack: JobPack
  evidenceRef?: string
  /**
   * 办结方式 · 行政一眼
   * auto = AI/系统清算 · manual = 人确认办结
   */
  settleMode?: DissolveMode
  /** 办结操作人显示名（人工时必填） */
  settledByName?: string
  settledById?: string
  /** 解散方式 */
  dissolveMode?: DissolveMode
  /** 解散操作人（人工时） */
  dissolvedByName?: string
}

export interface ArchiveRecord {
  id: string
  matterId: string
  matterTitle: string
  action: ArchiveAction
  actorId: string
  actorName: string
  targets: string[]
  channel: ArchiveChannel
  jobPack: JobPack
  result: string
  ts: number
  evidenceRef?: string
  convId?: string
  /** 行政异常标记 */
  abnormal?: boolean
}

export interface SlaPolicy {
  id: string
  nodeLabel: string
  cycleHours: number
  autoRemind: boolean
  autoSuggestGroup: boolean
  smsUrge: boolean
  voiceUrge: boolean
  enabled: boolean
  /** Demo 绑定事项 · tick 只打此 matterId，禁止跟 activeConv */
  boundMatterId: string
  boundMatterTitle: string
  /** 催办对象展示名 */
  targetNames: string[]
  /** 无群时同步助理线程 */
  assistantThreadId: string
  jobPack?: JobPack
  /** 上次模拟催办时间 */
  lastTickAt?: number
}

export interface CollabSuggest {
  matterId: string
  matterTitle: string
  diagnosis: string
  question: string
  stakeholderIds: string[]
  preferredKind: ImConvKind
  crossDomainWarn?: boolean
  /** 发起时写入，绑定来时路 */
  assistantThreadId?: string
  /**
   * create = 建议新建协同（默认）
   * return = 群还在、事未结 → 建议回到原群（不自动建群）
   */
  actionMode?: 'create' | 'return'
  /** return 时目标会话 */
  returnConvId?: string
  /** 按钮文案 */
  ctaLabel?: string
  /** 建议群名（create 时尚未建群）· 接受后与沟通侧栏 / 管理端事件主标题一致 */
  groupTitle?: string
  /** bottleneck=S1 · andon=S2 · challenge=S3 · trace=S4 直查直追（无 Andon） */
  scene?: 'bottleneck' | 'andon' | 'challenge' | 'trace'
  /** 入诊消息（拍照/看板） */
  originCaptureMsgId?: string
  /** 诊断消息（本条协同建议卡所在气泡） */
  originAssistantMsgId?: string
  /** 人读定位 */
  originLocator?: string
  /** S3 两造 / S4 分歧主张 · challenge | trace */
  sides?: { label: string; claim: string }[]
}

/** AI 推动群显示名 · 与会话 title / 管理端事件主标题同一真源 */
export const AI_PUSH_GROUP_TITLE: Record<string, string> = {
  'im-g-a17': '入库 · 华通五金 A-17 · AI推动',
  'im-g-urgent': '紧急补料 · AI推动',
  'im-g-exp': '差旅报销 · AI推动',
  'im-g-line2': '二号线异常 · AI推动',
  'im-g-line4': '四号线异常 · AI推动',
  'im-g-line5': '五号线异常 · AI推动',
  'im-g-line6': '六号线异常 · AI推动',
  'im-g-line7': '七号线异常 · AI推动',
  'im-g-bin-cool': '容器回收 · 冷静期',
  'im-g-qc-manual': '质检 Q-88 · 已结案',
  'im-g-out-done': '出库 SO-8841 · 已结案',
  'im-g-rma-timeout': '退货 RMA-220 · AI推动',
  'im-g-rate': '完成率对质 · AI推动',
}

/** 把 AI 推动群钉到助理入诊/诊断 · mock 与运行时共用 */
export function pinOrigin(p: {
  threadTitle: string
  captureMsgId: string
  diagnoseMsgId: string
  source: string
  matterId: string
  convId: string
  groupTitle?: string
}): Pick<ImConversation, 'originCaptureMsgId' | 'originAssistantMsgId' | 'originLocator'> {
  const groupTitle = p.groupTitle ?? AI_PUSH_GROUP_TITLE[p.convId] ?? p.convId
  return {
    originCaptureMsgId: p.captureMsgId,
    originAssistantMsgId: p.diagnoseMsgId,
    originLocator: `助理「${p.threadTitle}」入诊 #${p.captureMsgId} · 诊断 #${p.diagnoseMsgId} · 数据源 ${p.source} · 工作记录 ${p.matterId} · 协同群「${groupTitle}」#${p.convId}`,
  }
}

export interface ImCtxMenu {
  msgId: string
  x: number
  y: number
}

export interface ImForwardPayload {
  text: string
  matterId?: string
  matterTitle?: string
  messages?: ImMessage[]
}
