/**
 * Buddy v2 IM Store — 会话 · 附件 · 转发/多选 · 档案 · SLA
 * 上游：助理诊断卡 / 工作记录「发起协同」
 * 下游：行政档案 · 管理端治理
 */
import { computed, ref, toRaw, triggerRef } from 'vue'
import type { JobPack } from '../types'
import { mockImageDataUrl, mockVideoPosterDataUrl } from '../demo-media'
import type { ImageSceneId } from '../demo-media'
import {
  BUDDY_AI_ID,
  MOCK_UPLOAD_FILES,
  MOCK_UPLOAD_IMAGES,
  ORG_DEPT_ORDER,
  SEED_ARCHIVES,
  SEED_CONTACTS,
  SEED_CONVERSATIONS,
  SEED_DISSOLVE_POLICY,
  SEED_ANDON_POLICY,
  SEED_JOURNEYS,
  SEED_SLA,
} from './seed'
import type {
  AndonCardState,
  AndonConfirmMedia,
  AndonReassignOffer,
  ArchiveAction,
  ArchiveChannel,
  ArchiveRecord,
  CollabSuggest,
  DissolveMode,
  ImContact,
  ImConversation,
  ImCtxMenu,
  ImDissolvePolicy,
  ImAndonPolicy,
  ImForwardPayload,
  ImMessage,
  ImRecordLine,
  JourneyRecord,
  AdminEventSim,
  CloseConfirmDraft,
  MatterCase,
  MatterCaseStatus,
  MatterCaseType,
  MatterTimelineEvent,
  MatterTimelineKind,
  RewritePreviewDraft,
  SlaPolicy,
  VoiceCallLine,
  VoiceCallSession,
  VoiceCallSummary,
} from './types'
import { pinOrigin } from './types'
import {
  bridgeAlignMatterTitle,
  bridgeApplyMatterDone,
  bridgeApplyMatterRewrite,
  bridgeAutoSync,
  bridgeGetMatterSnapshot,
  bridgeOpenAssistantOnly,
  bridgeOpenAssistantWithBrief,
} from './bridge'

function uid(prefix: string) {
  return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`
}

const contacts = ref<ImContact[]>(structuredClone(SEED_CONTACTS))
const conversations = ref<ImConversation[]>(
  structuredClone(SEED_CONVERSATIONS).map((c) => ({
    ...c,
    lastActiveAt: c.lastActiveAt ?? c.updatedAt,
  })),
)
/** 群消息写入后 +1，管理端旁路模拟时聊天窗也能立刻跟上 */
const imUiRev = ref(0)
function bumpImUi() {
  imUiRev.value += 1
  triggerRef(conversations)
  triggerRef(archives)
  triggerRef(journeys)
  publishImSync()
}

/** 换成新会话对象，避免 computed 因同一引用不通知聊天窗 */
function republishConv(id: string) {
  const i = conversations.value.findIndex((c) => c.id === id)
  if (i < 0) return
  const cur = conversations.value[i]!
  const list = conversations.value.slice()
  list[i] = { ...cur, messages: cur.messages.slice() }
  conversations.value = list
  bumpImUi()
}
const activeConvId = ref<string>('im-g-wh-daily')
const imDraft = ref('')
const archives = ref<ArchiveRecord[]>(structuredClone(SEED_ARCHIVES))
const journeys = ref<JourneyRecord[]>(structuredClone(SEED_JOURNEYS))

const IM_SYNC_KEY = 'buddy-v2-im-sync'
const imSyncTabId = `im-${Math.random().toString(36).slice(2, 10)}`
let imSyncing = false
let imSyncBc: BroadcastChannel | null = null

function cloneImJson<T>(v: T): T {
  return JSON.parse(JSON.stringify(toRaw(v))) as T
}

function normalizeDissolvedConversations(list: ImConversation[]) {
  /** 修复旧落盘：lifecycle 已 closed 但 dissolved 未置位 → 刷新后群又出现在列表 */
  for (const c of list) {
    if (c.lifecycle === 'closed' && c.category === 'ai_push' && c.kind === 'group' && !c.dissolved) {
      c.dissolved = true
    }
  }
  return list
}

function applyImSync(payload: {
  tabId?: string
  conversations?: ImConversation[]
  archives?: ArchiveRecord[]
  journeys?: JourneyRecord[]
}) {
  if (!payload?.conversations || payload.tabId === imSyncTabId) return
  imSyncing = true
  conversations.value = normalizeDissolvedConversations(payload.conversations)
  if (payload.archives) archives.value = payload.archives
  if (payload.journeys) journeys.value = payload.journeys
  imUiRev.value += 1
  triggerRef(conversations)
  imSyncing = false
}

function publishImSync() {
  if (imSyncing) return
  if (typeof window === 'undefined') return
  const payload = {
    tabId: imSyncTabId,
    conversations: cloneImJson(conversations.value),
    archives: cloneImJson(archives.value),
    journeys: cloneImJson(journeys.value),
  }
  try {
    window.localStorage.setItem(IM_SYNC_KEY, JSON.stringify(payload))
  } catch {
    /* 配额忽略 */
  }
  imSyncBc?.postMessage(payload)
}

function installImSyncBus() {
  if (typeof window === 'undefined') return
  if (imSyncBc) return
  if (typeof BroadcastChannel !== 'undefined') {
    imSyncBc = new BroadcastChannel(IM_SYNC_KEY)
    imSyncBc.onmessage = (ev) => applyImSync(ev.data)
  }
  window.addEventListener('storage', (e) => {
    if (e.key !== IM_SYNC_KEY || !e.newValue) return
    try {
      applyImSync(JSON.parse(e.newValue) as Parameters<typeof applyImSync>[0])
    } catch {
      /* ignore */
    }
  })
  try {
    const raw = window.localStorage.getItem(IM_SYNC_KEY)
    if (raw) applyImSync(JSON.parse(raw) as Parameters<typeof applyImSync>[0])
  } catch {
    /* ignore */
  }
}
installImSyncBus()
const slaPolicies = ref<SlaPolicy[]>(structuredClone(SEED_SLA))
/** 事结解散冷静期（企业可配 · 默认 24h） */
const dissolvePolicy = ref<ImDissolvePolicy>(structuredClone(SEED_DISSOLVE_POLICY))
/** S2 · 异常卡未认领时效 */
const andonPolicy = ref<ImAndonPolicy>(structuredClone(SEED_ANDON_POLICY))
const andonReassignOpen = ref(false)
const andonRejectOpen = ref(false)
const andonRejectReason = ref('')
const andonTimeoutNoteOpen = ref(false)
const andonTimeoutNote = ref('')
const andonTimeoutOfferId = ref('')
const andonOnsiteOpen = ref(false)
const onsiteNote = ref('')
const onsiteImages = ref<string[]>([])
const onsiteVideoOn = ref(false)
const mobileImView = ref<'list' | 'chat'>('list')
const groupPanelOpen = ref(false)
/** 通讯录面板：单聊 / 建群 / 加成员 */
const contactsOpen = ref(false)
const contactsMode = ref<'dm' | 'create_group' | 'add_members'>('dm')
const contactSearch = ref('')
const contactPickIds = ref<string[]>([])
const forwardOpen = ref(false)
const forwardPayload = ref<ImForwardPayload | null>(null)
/** 点开合并转发包详情 */
const recordDetail = ref<ImMessage | null>(null)
const lastWarn = ref('')
const meId = ref('c-zhang')

/** + 附件面板 */
const attachPanelOpen = ref(false)
/** + 面板：根菜单(拍照/相册/文件) · 选文件 */
const attachSheetView = ref<'root' | 'files' | 'records'>('root')
/** 相册/拍照轮询下标，避免每次同一张 */
let attachImageCursor = 0
let attachFileCursor = 0
/** 右键/长按 */
const ctxMenu = ref<ImCtxMenu | null>(null)
/** 多选模式 */
const selectMode = ref(false)
const selectedMsgIds = ref<string[]>([])
/** 轻提示（复制成功等） */
const toast = ref('')
let toastTimer: number | null = null

/** S5 · 回写确认层 */
const rewritePreview = ref<RewritePreviewDraft | null>(null)
/** S5 · 办结解散确认层 */
const closeConfirm = ref<CloseConfirmDraft | null>(null)
/** S5 · 最近一次已确认回写的结论（供办结引用） */
const lastRewriteConclusion = ref<Record<string, string>>({})

function showToast(text: string) {
  toast.value = text
  const g = globalThis as typeof globalThis & {
    clearTimeout?: (id: number) => void
    setTimeout?: (fn: () => void, ms: number) => number
  }
  if (toastTimer != null) g.clearTimeout?.(toastTimer)
  if (typeof g.setTimeout === 'function') {
    toastTimer = g.setTimeout(() => {
      toast.value = ''
      toastTimer = null
    }, 2800)
  }
}

const activeConv = computed(() => {
  const hit = conversations.value.find((c) => c.id === activeConvId.value)
  return hit ?? conversations.value[0]!
})

/** 当前打开的聊天消息（版本号变化必出新数组，管理端模拟也能刷窗） */
const liveMessages = computed(() => {
  void imUiRev.value
  return [...(activeConv.value?.messages ?? [])]
})

/** 列表：最近交流置顶 · 低频沉没 */
const visibleConversations = computed(() => {
  void imUiRev.value
  return conversations.value
    .filter((c) => !c.dissolved)
    .slice()
    .sort((a, b) => activityAt(b) - activityAt(a))
})

function activityAt(c: ImConversation) {
  return Math.max(c.lastActiveAt ?? 0, c.updatedAt)
}

const unreadTotal = computed(() =>
  visibleConversations.value.reduce((n, c) => n + (c.unread || 0), 0),
)

const selectedCount = computed(() => selectedMsgIds.value.length)

/** 转发目标：所有未解散会话（含群/单聊），排除当前 */
const forwardTargets = computed(() =>
  conversations.value
    .filter((c) => !c.dissolved && c.id !== activeConvId.value)
    .sort((a, b) => activityAt(b) - activityAt(a)),
)

const abnormalJourneys = computed(() =>
  journeys.value.filter((j) => j.level === 'abnormal'),
)

/** 事件档案 · 检索与详情选中 */
const matterCaseQuery = ref('')
const matterCaseStatusFilter = ref<MatterCaseStatus | '全部'>('全部')
const matterCaseTypeFilter = ref<MatterCaseType | '全部'>('全部')
const selectedMatterId = ref<string | null>(null)

const JOB_PACK_LABEL: Record<JobPack, string> = {
  warehouse: '仓储',
  workshop: '车间',
  finance: '财务',
  admin_oa: '行政',
  general: '通用',
}

function inferMatterCaseType(
  title: string,
  tags: string[],
  jobPack: JobPack,
  flowScene?: ImConversation['flowScene'],
): MatterCaseType {
  if (flowScene === 'trace') return '直查直追'
  if (flowScene === 'challenge') return '汇报质疑'
  if (flowScene === 'andon') return '产线异常'
  if (flowScene === 'bottleneck') return '审批卡点'
  const t = `${title} ${tags.join(' ')}`
  // S4 白名单必须先于「批次→审批卡点」，否则直查标题会误入 S1
  if (/直查|追责|领料断链|L-8821|M-4410|在库直查/.test(t) || tags.some((x) => /直查|待定责|未定责/.test(x)))
    return '直查直追'
  if (/退货|RMA/i.test(t)) return '退货异常'
  if (/完成率对质|口径复核|抽检与过账|考核引用|非瞒报/.test(t)) return '汇报质疑'
  if (/异常|线体|缺料|Andon|停线/.test(t)) return '产线异常'
  if (/出库|SO[-‑]?\d/i.test(t)) return '出库协同'
  if (/质检/.test(t)) return '事项协同'
  if (/对账|汇报|完成率|质疑/.test(t)) return '汇报质疑'
  if (/入库|审批|批次|待批|签批/.test(t) || tags.some((x) => /审批|待批/.test(x)))
    return '审批卡点'
  if (jobPack === 'workshop') return '产线异常'
  if (jobPack === 'warehouse') return '事项协同'
  return '事项协同'
}

function resolveMatterCaseStatus(
  journey: JourneyRecord | undefined,
  conv: ImConversation | undefined,
  actions: ArchiveRecord[],
): MatterCaseStatus {
  // 已清算/已散 → 已办结（终局）
  if (
    journey?.closedAt ||
    conv?.lifecycle === 'closed' ||
    conv?.lifecycle === 'settling' ||
    actions.some((a) => a.action === '办结' || a.action === '解散群')
  )
    return '已办结'
  // 超时/异常 = 卡点存档标签（仍在执行，非掐断）；列表用此态方便行政检索
  if (journey?.level === 'abnormal' || conv?.lifecycle === 'timeout_abnormal') return '超时异常'
  return '进行中'
}

/**
 * 事件档案聚合：以 matterId 为键
 * 行程 + 动作流水 + AI 推动会话 → 列表一眼看类型/状态/卡点
 */
const matterCases = computed((): MatterCase[] => {
  const map = new Map<string, {
    title: string
    jobPack: JobPack
    convId?: string
    convTitle?: string
    journey?: JourneyRecord
    actions: ArchiveRecord[]
  }>()

  const ensure = (matterId: string, title: string, jobPack: JobPack) => {
    let row = map.get(matterId)
    if (!row) {
      row = { title, jobPack, actions: [] }
      map.set(matterId, row)
    } else if (title && title.length > (row.title?.length ?? 0)) {
      row.title = title
    }
    return row
  }

  for (const j of journeys.value) {
    const row = ensure(j.matterId, j.matterTitle, j.jobPack)
    row.journey = j
    row.convId = j.convId
    row.convTitle = j.convTitle
  }
  for (const a of archives.value) {
    const row = ensure(a.matterId, a.matterTitle, a.jobPack)
    row.actions.push(a)
    if (a.convId && !row.convId) row.convId = a.convId
  }
  for (const c of conversations.value) {
    if (!c.matterId || !isAiPush(c)) continue
    const row = ensure(c.matterId, c.matterTitle ?? c.title, c.jobPack ?? 'general')
    row.convId = c.id
    row.convTitle = c.title
  }

  const list: MatterCase[] = []
  for (const [matterId, row] of map) {
    const actions = [...row.actions].sort((a, b) => a.ts - b.ts)
    const journey = row.journey
    const conv = row.convId
      ? conversations.value.find((c) => c.id === row.convId)
      : conversations.value.find((c) => c.matterId === matterId && isAiPush(c))
    const tags = journey?.bottleneckTags?.length
      ? journey.bottleneckTags
      : actions
          .filter(
            (a) =>
              a.abnormal ||
              a.action === '催办' ||
              a.action === '超时异常' ||
              a.action === '现场异常' ||
              a.action === '补超时理由' ||
              a.action === 'Andon升级',
          )
          .slice(-3)
          .map((a) => {
            if (a.action === '超时异常') return a.actorId === 'system' ? '超时异常' : `超时未接·${a.actorName}`
            if (a.action === '现场异常') return '现场异常'
            if (a.action === '补超时理由') return '已补超时理由'
            if (a.action === 'Andon升级') return '未认领升级'
            return a.action
          })
    const status = resolveMatterCaseStatus(journey, conv, actions)
    const stakeholders =
      journey?.stakeholders?.length
        ? journey.stakeholders
        : Array.from(
            new Set(
              actions.flatMap((a) => [a.actorName, ...a.targets]).filter(Boolean),
            ),
          ).slice(0, 6)
    const startedAt =
      journey?.startedAt ??
      actions[0]?.ts ??
      conv?.messages[0]?.at ??
      Date.now()
    const updatedAt = Math.max(
      journey?.closedAt ?? 0,
      journey?.startedAt ?? 0,
      actions.at(-1)?.ts ?? 0,
      conv?.updatedAt ?? 0,
      startedAt,
    )
    const problem = journey?.problem ?? actions.find((a) => a.action === '建群')?.result ?? ''
    const conclusion =
      journey?.conclusion ??
      actions.find((a) => a.action === '办结' || a.action === '结论回写')?.result ??
      (status === '进行中' ? '进行中' : '')
    const bottleneck =
      tags[0] ??
      (status === '超时异常' ? '超 SLA 未闭环' : status === '已办结' ? '已闭环' : problem.slice(0, 18) || '—')

    // 办结/解散归因：行程优先，否则从档案反推
    const settleArch = [...actions].reverse().find((a) => a.action === '办结')
    const dissolveArch = [...actions].reverse().find((a) => a.action === '解散群')
    const settleMode =
      journey?.settleMode ??
      (settleArch
        ? settleArch.actorId === BUDDY_AI_ID || settleArch.actorId === 'system'
          ? 'auto'
          : 'manual'
        : undefined)
    const settledByName =
      journey?.settledByName ??
      (settleMode === 'manual' ? settleArch?.actorName : settleArch ? 'Buddy AI' : undefined)
    const dissolveMode =
      journey?.dissolveMode ??
      (dissolveArch
        ? dissolveArch.result.includes('人工') ||
          (dissolveArch.actorId !== 'system' && dissolveArch.actorId !== BUDDY_AI_ID)
          ? 'manual'
          : 'auto'
        : undefined)
    const dissolvedByName =
      journey?.dissolvedByName ??
      (dissolveMode === 'manual' ? dissolveArch?.actorName : dissolveArch ? '系统' : undefined)

    const displayTitle = conv?.title || row.convTitle || row.title
    const workRecordTitle = conv?.matterTitle || journey?.matterTitle || row.title
    const caseType = inferMatterCaseType(
      `${workRecordTitle} ${displayTitle}`,
      tags,
      row.jobPack,
      conv?.flowScene,
    )

    list.push({
      matterId,
      matterTitle: displayTitle,
      workRecordTitle,
      caseType,
      status,
      bottleneck,
      bottleneckTags: tags,
      stakeholders,
      jobPack: row.jobPack,
      jobPackLabel: JOB_PACK_LABEL[row.jobPack] ?? row.jobPack,
      convId: row.convId ?? conv?.id,
      convTitle: conv?.title ?? row.convTitle,
      startedAt,
      updatedAt,
      closedAt: journey?.closedAt,
      problem,
      conclusion,
      processBrief: journey?.processBrief ?? '',
      evidenceRef: journey?.evidenceRef ?? actions.find((a) => a.evidenceRef)?.evidenceRef,
      actionCount: actions.length,
      abnormal: status === '超时异常' || (!!journey && journey.level === 'abnormal'),
      settleMode,
      settledByName,
      dissolveMode,
      dissolvedByName,
      assistantThreadId: conv?.assistantThreadId ?? journey?.assistantThreadId,
      originCaptureMsgId: conv?.originCaptureMsgId,
      originAssistantMsgId: conv?.originAssistantMsgId,
      originLocator: conv?.originLocator,
    })
  }

  return list.sort((a, b) => {
    const rank = (s: MatterCaseStatus) =>
      s === '超时异常' ? 0 : s === '进行中' ? 1 : 2
    const d = rank(a.status) - rank(b.status)
    if (d !== 0) return d
    return b.updatedAt - a.updatedAt
  })
})

const matterCaseStats = computed(() => {
  const all = matterCases.value
  return {
    total: all.length,
    open: all.filter((c) => c.status === '进行中').length,
    abnormal: all.filter((c) => c.status === '超时异常').length,
    closed: all.filter((c) => c.status === '已办结').length,
  }
})

const filteredMatterCases = computed(() => {
  const q = matterCaseQuery.value.trim().toLowerCase()
  return matterCases.value.filter((c) => {
    if (matterCaseStatusFilter.value !== '全部' && c.status !== matterCaseStatusFilter.value)
      return false
    if (matterCaseTypeFilter.value !== '全部' && c.caseType !== matterCaseTypeFilter.value)
      return false
    if (!q) return true
    const hay = [
      c.matterTitle,
      c.workRecordTitle,
      c.convTitle,
      c.caseType,
      c.status,
      c.bottleneck,
      c.bottleneckTags.join(' '),
      c.stakeholders.join(' '),
      c.jobPackLabel,
      c.problem,
      c.conclusion,
      c.matterId,
    ]
      .join(' ')
      .toLowerCase()
    return hay.includes(q)
  })
})

const selectedMatterCase = computed(() => {
  if (!selectedMatterId.value) return null
  return matterCases.value.find((c) => c.matterId === selectedMatterId.value) ?? null
})

const selectedMatterActions = computed(() => {
  if (!selectedMatterId.value) return []
  return archives.value
    .filter((a) => a.matterId === selectedMatterId.value)
    .sort((a, b) => a.ts - b.ts)
})

/** 事件详情 · 对应行程台账（办结/异常真源） */
const selectedMatterJourney = computed(() => {
  if (!selectedMatterId.value) return null
  const c = selectedMatterCase.value
  return (
    journeys.value.find((j) => j.matterId === selectedMatterId.value) ??
    (c?.convId ? journeys.value.find((j) => j.convId === c.convId) : undefined) ??
    null
  )
})

function openMatterCase(matterId: string) {
  selectedMatterId.value = matterId
}

function closeMatterCase() {
  selectedMatterId.value = null
}

/**
 * 进管理端时：若沟通里正看着某事项，自动打开对应事件详情。
 * 模拟仍只认详情，不认「全库第一条待接应」。
 */
function syncAdminMatterFromActiveConv() {
  const mid = activeConv.value?.matterId
  if (!mid) return false
  if (!matterCases.value.some((c) => c.matterId === mid)) return false
  selectedMatterId.value = mid
  return true
}

/** 当前事件详情绑定的协同群（一事一群） */
function convForSelectedMatter(): ImConversation | undefined {
  const row = selectedMatterCase.value
  if (!row) return undefined
  if (row.convId) {
    const byId = conversations.value.find((c) => c.id === row.convId)
    if (byId) return byId
  }
  return conversations.value.find((c) => c.matterId === row.matterId && isAiPush(c))
}

/**
 * 管理端模拟对象：线体 + 问题 + 节点，全部来自打开的事件详情。
 */
const adminEventSim = computed((): AdminEventSim => {
  const row = selectedMatterCase.value
  const needDetail = '请先在事件档案打开一条详情，再模拟该事件'
  if (!row) {
    return {
      hasDetail: false,
      matterTitle: '',
      problem: '',
      convTitle: '',
      node: '',
      escalate: { ok: false, hint: needDetail },
      reassignTimeout: { ok: false, hint: needDetail },
      dissolveDue: { ok: false, hint: needDetail },
      traceTimeout: { ok: false, hint: needDetail },
    }
  }
  const conv = convForSelectedMatter()
  const andon = findAndon(conv)
  const offer = findPendingReassignOffer(conv)
  const pending = offer?.status === 'pending'
  const problem = row.problem || row.matterTitle
  let node = row.bottleneck || row.status
  if (conv?.dissolved) node = '通道已解散'
  else if (conv?.lifecycle === 'settling' && conv.dissolvePending) node = '办结冷静期'
  else if (pending && offer) node = `转派待接应 · ${offer.toName}`
  else if (andon && !andon.ownerId) node = andon.escalated ? '未认领 · 已升级警告' : '异常卡待认领'
  else if (andon?.ownerName) node = `已认领 · ${andon.ownerName}`

  const closed = !!conv?.dissolved
  let escalateHint = `模拟未认领超时 · ${row.matterTitle}`
  let escalateOk = false
  if (!conv) escalateHint = '该事件没有绑定协同群'
  else if (closed) escalateHint = '通道已解散'
  else if (!andon) escalateHint = '该事件没有异常卡，不能模拟未认领升级'
  else if (andon.ownerId) escalateHint = `已由 ${andon.ownerName} 认领 · 超时升级只针对未认领`
  else if (andon.escalated) escalateHint = '该异常卡已升级过 · 认领/转派/现场确认仍可继续'
  else escalateOk = true

  let reHint = pending && offer ? `模拟转派超时 · ${row.matterTitle} · 待 ${offer.toName} 接应` : ''
  let reOk = false
  if (!conv) reHint = '该事件没有绑定协同群'
  else if (closed) reHint = '通道已解散'
  else if (!andon) reHint = '该事件没有异常卡，不能模拟转派超时'
  else if (!pending) reHint = `「${row.matterTitle}」当前不是转派待接应`
  else reOk = true

  let dissHint = `模拟冷静期到期 · ${row.matterTitle}`
  let dissOk = false
  if (!conv) dissHint = '该事件没有绑定协同群'
  else if (closed) dissHint = '通道已解散'
  else if (!conv.dissolvePending || conv.lifecycle !== 'settling')
    dissHint = `「${row.matterTitle}」不在办结冷静期`
  else dissOk = true

  // S4 · 未定责超时：有 AI 推动群、非冷静期/已散、无 Andon 待认领卡（或明确 trace / 直查直追）
  const isTraceCase =
    conv?.flowScene === 'trace' ||
    row.caseType === '直查直追' ||
    /直查|追责|领料断链/.test(`${row.matterTitle} ${row.workRecordTitle ?? ''}`)
  let traceHint = `模拟未定责超时 · ${row.matterTitle}`
  let traceOk = false
  if (!conv) traceHint = '该事件没有绑定协同群（查结无群不可模拟超时）'
  else if (closed) traceHint = '通道已解散'
  else if (conv.lifecycle === 'settling') traceHint = '已进入冷静期 · 请用模拟冷静期到期'
  else if (andon && !andon.ownerId)
    traceHint = '该事件是异常卡待认领 · 请用「模拟未认领超时升级」'
  else if (!isTraceCase && andon)
    traceHint = '产线异常请用 Andon 升级/转派模拟'
  else if (!isTraceCase)
    traceHint = '仅直查直追（待定责）事件可模拟未定责超时'
  else if (conv.lifecycle === 'timeout_abnormal')
    traceHint = '已处于超时异常警告 · 催办/补材料/回写仍可继续'
  else traceOk = true

  return {
    hasDetail: true,
    matterId: row.matterId,
    matterTitle: row.matterTitle,
    problem,
    convId: conv?.id,
    convTitle: conv?.title ?? row.convTitle ?? '',
    node,
    escalate: { ok: escalateOk, hint: escalateHint },
    reassignTimeout: { ok: reOk, hint: reHint },
    dissolveDue: { ok: dissOk, hint: dissHint },
    traceTimeout: { ok: traceOk, hint: traceHint },
  }
})

function setMatterCaseStatusFilter(v: MatterCaseStatus | '全部') {
  matterCaseStatusFilter.value = v
}

function setMatterCaseTypeFilter(v: MatterCaseType | '全部') {
  matterCaseTypeFilter.value = v
}

function formatCaseTime(ts: number) {
  const d = new Date(ts)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function contactById(id: string) {
  if (id === BUDDY_AI_ID) {
    return {
      id: BUDDY_AI_ID,
      name: 'Buddy AI',
      dept: '系统',
      title: '助理',
      jobPack: 'general' as JobPack,
    }
  }
  return contacts.value.find((c) => c.id === id)
}

function displayName(conv: ImConversation, contactId: string) {
  const m = conv.members.find((x) => x.contactId === contactId)
  if (m?.nickname) return m.nickname
  return contactById(contactId)?.name ?? contactId
}

function closeCtx() {
  ctxMenu.value = null
}

function selectConv(id: string) {
  const c = conversations.value.find((x) => x.id === id)
  if (!c || c.dissolved) return
  activeConvId.value = id
  c.unread = 0
  clearMentionAlert(c, meId.value)
  markConvReadBy(c, meId.value)
  mobileImView.value = 'chat'
  groupPanelOpen.value = false
  closeAttachPanel()
  exitSelectMode()
  closeCtx()
  maybeEscalateAndon(c)
  maybeUrgeReassign(c)
  bumpImUi()
}

/** 当前身份是否应对该群闪红（被 @ 未读） */
function hasMentionAlert(c: ImConversation | null | undefined) {
  if (!c?.mentionAlertFor?.length) return false
  return c.mentionAlertFor.includes(meId.value)
}

function clearMentionAlert(c: ImConversation, contactId: string) {
  if (!c.mentionAlertFor?.length) return
  c.mentionAlertFor = c.mentionAlertFor.filter((id) => id !== contactId)
  if (!c.mentionAlertFor.length) c.mentionAlertFor = undefined
}

/** 人类成员（不含 Buddy AI）· 已读统计口径 */
function humanMemberIds(c: ImConversation) {
  return c.memberIds.filter((id) => id !== BUDDY_AI_ID)
}

function ensureReadBy(m: ImMessage): NonNullable<ImMessage['readBy']> {
  if (!m.readBy) m.readBy = []
  return m.readBy
}

function markMsgReadBy(m: ImMessage, contactId: string, at = Date.now()) {
  const list = ensureReadBy(m)
  if (list.some((r) => r.contactId === contactId)) return
  list.push({ contactId, at })
}

/** 打开会话 = 阅读：当前人对会话内消息记已读 */
function markConvReadBy(c: ImConversation, contactId: string) {
  const now = Date.now()
  for (const m of c.messages) {
    if (m.kind === 'system') continue
    markMsgReadBy(m, contactId, now)
  }
}

/**
 * 钉钉式已读拆分：已读 / 未读联系人 id
 * 发送者默认算已读
 */
function readReceiptSplit(c: ImConversation, m: ImMessage) {
  const humans = humanMemberIds(c)
  const readers = new Set((m.readBy ?? []).map((r) => r.contactId))
  readers.add(m.fromId)
  const readIds = humans.filter((id) => readers.has(id))
  const unreadIds = humans.filter((id) => !readers.has(id))
  return {
    readIds,
    unreadIds,
    readNames: readIds.map((id) => contactById(id)?.name ?? id),
    unreadNames: unreadIds.map((id) => contactById(id)?.name ?? id),
  }
}

/** 群：自己发的或 AI 主持句展示已读；单聊：自己发的 */
function shouldShowReadReceipt(c: ImConversation | null | undefined, m: ImMessage) {
  if (!c || m.kind === 'system') return false
  if (c.kind === 'dm') return m.fromId === meId.value
  if (c.kind !== 'group') return false
  return m.fromId === meId.value || m.fromId === BUDDY_AI_ID
}

function backToList() {
  mobileImView.value = 'list'
  closeAttachPanel()
  exitSelectMode()
  closeCtx()
}

/** 当前是否正在阅读该会话（PC 主区 / 手机聊天页） */
function isViewingConv(convId: string) {
  if (activeConvId.value !== convId) return false
  if (mobileImView.value === 'list') return false
  return true
}

/** 会话列表预览文案（与侧栏 / 手机列表一致） */
function previewFromMsg(m: ImMessage) {
  if (m.kind === 'file') return `[文件] ${m.fileName ?? m.text}`
  if (m.kind === 'image') return `[图片] ${m.text}`
  if (m.kind === 'task_card') return `[任务卡] ${m.matterTitle ?? m.text}`
  if (m.kind === 'andon_offer') {
    const o = m.reassignOffer
    if (!o || o.status === 'pending') return `[转派] 待 ${o?.toName ?? '接应人'} 确认`
    if (o.status === 'accepted') return `[转派] ${o.toName} 已接受`
    return `[转派] ${o.toName} 已拒绝`
  }
  if (m.kind === 'andon_card') {
    const a = m.andon
    if (a?.pendingOffer?.status === 'pending') return `[异常卡] 待 ${a.pendingOffer.toName} 接应`
    const st = a?.ownerName ? `已认领·${a.ownerName}` : '待认领'
    return `[异常卡] ${a?.line ?? m.matterTitle ?? ''} · ${st}`
  }
  if (m.kind === 'voice_call_summary') {
    const pending = m.callSummary?.pendingKeep ? '待确认' : '已保留'
    return `[语音摘要·${pending}] ${m.callSummary?.peerName ?? m.text}`
  }
  if (m.kind === 'chat_record')
    return `[聊天记录] ${m.recordCount ?? m.recordItems?.length ?? 0} 条`
  if (m.kind === 'system' || m.kind === 'ai_open')
    return m.text.replace(/\n/g, ' ').slice(0, 36)
  return m.text.replace(/\n/g, ' ').slice(0, 36)
}

/**
 * 人说话做事进对话；系统小字只留给 AI 拉人 / 催办 / 升级。
 * 写入后刷新列表：updatedAt · 预览 · 未读；人交流刷新 lastActiveAt。
 */
function pushActorSay(
  conv: ImConversation,
  text: string,
  opts?: { fromId?: string; mentionIds?: string[]; at?: number; id?: string },
) {
  const id = opts?.id ?? uid('imm')
  pushMsg({
    id,
    convId: conv.id,
    kind: 'text',
    fromId: opts?.fromId ?? meId.value,
    text,
    at: opts?.at ?? Date.now(),
    mentionIds: opts?.mentionIds,
  })
  return id
}

function pushMsg(m: ImMessage) {
  const conv = conversations.value.find((c) => c.id === m.convId)
  if (!conv) return
  /** 已解散仍允许写入解散系统句；其它消息拒收 */
  if (conv.dissolved && m.kind !== 'system') return
  /** 发出即已读（发送者） */
  if (m.kind !== 'system') {
    const rb = ensureReadBy(m)
    if (!rb.some((r) => r.contactId === m.fromId)) {
      rb.push({ contactId: m.fromId, at: m.at })
    }
  }
  conv.messages = [...conv.messages, m]
  conv.updatedAt = m.at
  conv.previewHint = previewFromMsg(m)
  if (isViewingConv(conv.id)) {
    conv.unread = 0
    if (m.kind !== 'system') markMsgReadBy(m, meId.value, m.at)
  } else {
    conv.unread = (conv.unread || 0) + 1
  }
  /** AI 推动事件群 @ 某人 → 被 @ 方列表闪红（正在看群则不闪） */
  if (
    isAiPush(conv) &&
    m.mentionIds?.length &&
    m.kind !== 'system'
  ) {
    const alert = new Set(conv.mentionAlertFor ?? [])
    for (const id of m.mentionIds) {
      if (id === m.fromId || id === BUDDY_AI_ID) continue
      if (isViewingConv(conv.id) && id === meId.value) continue
      alert.add(id)
    }
    conv.mentionAlertFor = alert.size ? [...alert] : undefined
  }
  bumpImUi()
  // 有效交流：人消息 / 补材料文件图 / 任务卡动作反馈 → 置顶 + 可能重计冷静期
  if (isHumanActivityMsg(m)) {
    conv.lastActiveAt = m.at
    if (conv.dissolvePending && conv.lifecycle === 'settling') {
      rescheduleDissolve(conv, m.at, true)
    }
  }
}

function isHumanActivityMsg(m: ImMessage) {
  if (m.fromId === BUDDY_AI_ID) return false
  if (m.kind === 'system' || m.kind === 'ai_open' || m.kind === 'dissolve_notice') return false
  if (m.kind === 'close_suggest') return false
  return true
}

function sendText(text?: string) {
  const body = (text ?? imDraft.value).trim()
  if (!body) return
  const conv = activeConv.value
  if (!conv || conv.dissolved) return
  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'text',
    fromId: meId.value,
    text: body,
    at: Date.now(),
  })
  imDraft.value = ''
  closeAttachPanel()
}

function openAttachPanel() {
  attachSheetView.value = 'root'
  attachPanelOpen.value = true
  closeCtx()
}

function closeAttachPanel() {
  attachPanelOpen.value = false
  attachSheetView.value = 'root'
}

function toggleAttachPanel() {
  if (attachPanelOpen.value) closeAttachPanel()
  else openAttachPanel()
}

function sendMockFile(fileId: string) {
  const meta = MOCK_UPLOAD_FILES.find((f) => f.id === fileId)
  const conv = activeConv.value
  if (!meta || !conv || conv.dissolved) return
  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'file',
    fromId: meId.value,
    text: meta.caption,
    fileName: meta.fileName,
    fileSize: meta.fileSize,
    fileExt: meta.fileExt,
    at: Date.now(),
  })
  closeAttachPanel()
}

function sendMockImage(scene: ImageSceneId, label: string) {
  const conv = activeConv.value
  if (!conv || conv.dissolved) return
  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'image',
    fromId: meId.value,
    text: label,
    imageUrl: mockImageDataUrl(scene),
    at: Date.now(),
  })
  closeAttachPanel()
}

/** 拍照 · Mock 摄像头取景 */
function pickAttachCamera() {
  const pool = MOCK_UPLOAD_IMAGES.filter((x) => x.scene === 'goods' || x.scene === 'board')
  const list = pool.length ? pool : MOCK_UPLOAD_IMAGES
  const hit = list[attachImageCursor % list.length]!
  attachImageCursor += 1
  sendMockImage(hit.scene, `拍照 · ${hit.label}`)
}

/** 相册 · Mock 选图 */
function pickAttachAlbum() {
  const hit = MOCK_UPLOAD_IMAGES[attachImageCursor % MOCK_UPLOAD_IMAGES.length]!
  attachImageCursor += 1
  sendMockImage(hit.scene, `图片 · ${hit.label}`)
}

/** 文件 · 进入选文件；无子项时直接轮询发一份 */
function pickAttachFile() {
  if (MOCK_UPLOAD_FILES.length <= 1) {
    const hit = MOCK_UPLOAD_FILES[0]
    if (hit) sendMockFile(hit.id)
    return
  }
  attachSheetView.value = 'files'
}

function pickAttachFileQuick() {
  const hit = MOCK_UPLOAD_FILES[attachFileCursor % MOCK_UPLOAD_FILES.length]!
  attachFileCursor += 1
  sendMockFile(hit.id)
}

function openWorkRecordAttach() {
  attachSheetView.value = 'records'
  attachPanelOpen.value = true
  closeCtx()
}

/**
 * 将工作记录以任务卡发到当前会话（单聊/群聊不限，不自动建群）
 */
function sendWorkRecordCard(p: {
  matterId: string
  matterTitle: string
  matterStatus: string
  text: string
}) {
  const conv = activeConv.value
  if (!conv || conv.dissolved) {
    showToast('请先打开一个会话')
    return
  }
  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'task_card',
    fromId: meId.value,
    text: p.text,
    at: Date.now(),
    matterId: p.matterId,
    matterTitle: p.matterTitle,
    matterStatus: p.matterStatus,
  })
  closeAttachPanel()
  showToast('已发送工作记录到当前会话')
}

function pushArchive(partial: Omit<ArchiveRecord, 'id' | 'ts'> & { ts?: number }) {
  archives.value.unshift({
    id: uid('ar'),
    ts: partial.ts ?? Date.now(),
    ...partial,
  })
}

/** 阶段轨去重：同阶段只留一格（催办/补材料仍追加，避免冲掉 S1 过程） */
function timelineStageKey(kind: MatterTimelineKind, label: string): string | null {
  if (kind === 'nudge' || kind === 'evidence' || kind === 'timeout_note') return null
  if (kind === 'escalate' && /接应超时/.test(label)) return 'reassign_timeout'
  if (kind === 'escalate') return 'claim_escalate'
  return kind
}

/** S1 · 写入事项时间线 */
function pushTimeline(
  conv: ImConversation,
  kind: MatterTimelineKind,
  label: string,
  actorName: string,
  brief?: string,
  at?: number,
  extra?: { msgId?: string; tone?: 'warn' | 'error' },
) {
  if (!conv.timeline) conv.timeline = []
  const ev: MatterTimelineEvent = {
    id: uid('tl'),
    kind,
    label,
    actorName,
    at: at ?? Date.now(),
    brief,
    msgId: extra?.msgId,
    tone: extra?.tone,
  }
  const stage = timelineStageKey(kind, label)
  if (stage) {
    const idx = conv.timeline.findIndex((e) => timelineStageKey(e.kind, e.label) === stage)
    if (idx >= 0) {
      const prev = conv.timeline[idx]!
      conv.timeline[idx] = { ...ev, id: prev.id }
      conv.timeline = [...conv.timeline]
      return
    }
  }
  conv.timeline = [...conv.timeline, ev]
}

function timelineTone(ev: MatterTimelineEvent): 'ok' | 'warn' | 'error' {
  if (ev.tone) return ev.tone
  if (ev.kind === 'escalate' && /接应超时/.test(ev.label)) return 'error'
  if (ev.kind === 'escalate') return 'warn'
  if (ev.kind === 'onsite' && /现场异常/.test(ev.label)) return 'error'
  return 'ok'
}

function resolveTimelineAnchor(conv: ImConversation, ev: MatterTimelineEvent): string | undefined {
  if (ev.msgId && conv.messages.some((m) => m.id === ev.msgId)) return ev.msgId
  const last = (pred: (m: ImMessage) => boolean) =>
    [...conv.messages].reverse().find(pred)?.id
  if (ev.kind === 'diagnose' || ev.kind === 'open_collab') {
    return conv.messages.find((m) => m.kind === 'ai_open')?.id
  }
  if (ev.kind === 'claim') return last((m) => m.kind === 'text' && /已认领/.test(m.text))
  if (ev.kind === 'reassign_ask') return last((m) => m.kind === 'andon_offer')
  if (ev.kind === 'reassign') return last((m) => m.kind === 'text' && /已接受转派/.test(m.text))
  if (ev.kind === 'reassign_reject') return last((m) => m.kind === 'text' && /拒绝/.test(m.text))
  if (ev.kind === 'escalate') {
    if (timelineTone(ev) === 'error') return last((m) => /行政警告/.test(m.text))
    return last((m) => m.kind === 'system' && /超时升级/.test(m.text))
  }
  if (ev.kind === 'onsite') return last((m) => m.kind === 'text' && /现场确认/.test(m.text))
  if (ev.kind === 'nudge') return last((m) => m.kind === 'text' && /催办/.test(m.text ?? ''))
  if (ev.kind === 'evidence') return last((m) => m.kind === 'file' || m.kind === 'image')
  if (ev.kind === 'rewrite')
    return last(
      (m) =>
        m.kind === 'task_card' && /回写/.test(`${m.matterStatus ?? ''} ${m.text}`),
    )
  if (ev.kind === 'close')
    return last(
      (m) =>
        m.kind === 'dissolve_notice' ||
        m.kind === 'close_suggest' ||
        /办结|清算/.test(m.text),
    )
  if (ev.kind === 'timeout_note') return last((m) => /超时/.test(m.text) && /理由|说明/.test(m.text))
  return undefined
}

const focusImMsgId = ref<string | null>(null)
const focusImNonce = ref(0)

function jumpToTimeline(ev: MatterTimelineEvent) {
  const conv = activeConv.value
  if (!conv) return
  const id = resolveTimelineAnchor(conv, ev)
  if (!id) {
    showToast('该进度在群里还没有对应消息')
    return
  }
  focusImMsgId.value = id
  focusImNonce.value += 1
  const later = typeof window !== 'undefined' ? window.setTimeout.bind(window) : setTimeout
  later(() => {
    if (focusImMsgId.value === id) focusImMsgId.value = null
  }, 2200)
}

function awaitingRewrite(conv?: ImConversation | null) {
  if (!conv || !isAiPush(conv)) return false
  if (conv.lifecycle === 'closed' || conv.lifecycle === 'settling') return false
  return !!findAndon(conv)?.confirmedAt
}

/** 事项通道是否展示卡上三键（催办/补材料/回写）
 * 超时挂起仍可操作；仅清算中/已解散禁用
 */
function liveTaskCard(conv?: ImConversation | null): ImMessage | undefined {
  if (!conv?.matterId) return undefined
  const cards = conv.messages.filter((x) => x.kind === 'task_card' && x.matterId === conv.matterId)
  return cards.at(-1)
}

function canMatterCardActions(conv?: ImConversation | null, m?: ImMessage | null) {
  if (!conv || !m || !isAiPush(conv)) return false
  if (conv.lifecycle === 'closed' || conv.lifecycle === 'settling') return false
  if (m.kind !== 'task_card') return false
  if (!conv.matterId || m.matterId !== conv.matterId) return false
  return liveTaskCard(conv)?.id === m.id
}

function isAndonSuggest(suggest: CollabSuggest) {
  return suggest.scene === 'andon'
}

function findAndonMsg(conv: ImConversation) {
  const live = conv.messages.filter((m) => m.kind === 'andon_card' && m.andon && !m.andon.superseded)
  return live.at(-1) ?? conv.messages.find((m) => m.kind === 'andon_card' && m.andon)
}

function findAndon(conv?: ImConversation | null): AndonCardState | undefined {
  if (!conv) return undefined
  return findAndonMsg(conv)?.andon
}

/** 待接应以接应消息为准，并回写到异常卡，避免卡与气泡不同步 */
function findPendingReassignOffer(conv?: ImConversation | null): AndonReassignOffer | undefined {
  if (!conv) return undefined
  const onCard = findAndon(conv)?.pendingOffer
  if (onCard?.status === 'pending') return onCard
  for (let i = conv.messages.length - 1; i >= 0; i--) {
    const o = conv.messages[i]?.reassignOffer
    if (o?.status === 'pending') {
      const andon = findAndon(conv)
      if (andon) andon.pendingOffer = o
      return o
    }
  }
  return undefined
}

function canAndonCardActions(conv?: ImConversation | null, m?: ImMessage | null) {
  if (!conv || !m || !isAiPush(conv)) return false
  if (conv.lifecycle === 'closed' || conv.lifecycle === 'settling') return false
  if (m.kind !== 'andon_card' || !m.andon) return false
  if (m.andon.superseded) return false
  if (!conv.matterId || m.matterId !== conv.matterId) return false
  return true
}

function andonReassignTargets(conv?: ImConversation | null) {
  if (!conv) return []
  const ownerId = findAndon(conv)?.ownerId
  const inGroup = new Set(conv.memberIds)
  return contacts.value
    .filter((c) => c.id !== BUDDY_AI_ID && c.id !== meId.value && c.id !== ownerId)
    .slice()
    .sort((a, b) => Number(inGroup.has(b.id)) - Number(inGroup.has(a.id)))
}

function isInAndonGroup(conv: ImConversation, id: string) {
  return conv.memberIds.includes(id)
}

function pullPeerIntoAndonGroup(conv: ImConversation, peerId: string) {
  if (conv.memberIds.includes(peerId) || peerId === BUDDY_AI_ID) return false
  conv.memberIds.push(peerId)
  conv.members.push({ contactId: peerId, role: 'member', nickname: '转派接应' })
  return true
}

function defaultAndonState(suggest: CollabSuggest): AndonCardState {
  const hours = andonPolicy.value.claimHours
  return {
    line: /线体/.test(suggest.matterTitle) ? '二号线 · 线体 3' : suggest.matterTitle.slice(0, 16),
    defect: suggest.diagnosis.slice(0, 36) || '现场异常待确认',
    suggestedAction: '确认数量与可否调拨后回写',
    claimDueAt: Date.now() + Math.max(0.1, hours) * 3600000,
    escalateToId: 'c-chen',
    escalateToName: '陈主管',
  }
}

function patchAndonStatus(conv: ImConversation) {
  const msg = findAndonMsg(conv)
  if (!msg?.andon) return
  const a = msg.andon
  msg.matterStatus = a.pendingOffer?.status === 'pending'
    ? `转派待接应 · ${a.pendingOffer.toName}`
    : a.confirmedAt
    ? a.confirmKind === 'scene_abnormal'
      ? '已现场确认 · 发现异常'
      : '已现场确认 · 情况属实'
    : a.ownerName
      ? `已认领 · ${a.ownerName}`
      : a.escalated
        ? '超时未认领 · 已升级'
        : '待认领'
  msg.text = `${a.line} · ${a.defect} · ${msg.matterStatus}`
}

function maybeEscalateAndon(conv: ImConversation, force = false) {
  if (!andonPolicy.value.enabled && !force) return false
  const andon = findAndon(conv)
  if (!andon || andon.ownerId || andon.escalated) return false
  if (!force && Date.now() < andon.claimDueAt) return false
  return escalateAndon(conv.id)
}

function escalateAndon(convId: string) {
  const conv = conversations.value.find((c) => c.id === convId)
  if (!conv) return false
  const msg = findAndonMsg(conv)
  if (!msg?.andon || msg.andon.ownerId) return false
  if (msg.andon.escalated) return true
  const who = msg.andon.escalateToName ?? '上级'
  const whoId = msg.andon.escalateToId
  msg.andon.escalated = true
  conv.lifecycle = 'timeout_abnormal'
  patchAndonStatus(conv)
  const sysId = uid('imm')
  pushTimeline(conv, 'escalate', '升级', 'Buddy AI', `未认领超时 · @${who}`, undefined, {
    msgId: sysId,
    tone: 'warn',
  })
  pushMsg({
    id: sysId,
    convId: conv.id,
    kind: 'system',
    fromId: BUDDY_AI_ID,
    text: `【超时升级】异常卡仍未认领 · 已 @${who} · 卡点警告全员可见 · 认领/转派/现场确认仍可继续`,
    at: Date.now(),
    mentionIds: whoId ? [whoId] : undefined,
  })
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: 'Andon升级',
    actorId: 'system',
    actorName: '系统',
    targets: [who],
    channel: 'system',
    jobPack: conv.jobPack ?? 'general',
    result: `未认领超时 · 升级 ${who}`,
    convId: conv.id,
    abnormal: true,
  })
  autoSyncToAssistant(conv, 'Andon升级', `未认领超时 · 已 @${who} · 警告挂起 · 步骤仍可继续`)
  showToast(`已升级 @${who} · 步骤仍可继续`)
  return true
}

/** S4 · 治理「模拟未定责超时」：只打当前事件详情绑定群 */
function simulateTraceTimeout() {
  const sim = adminEventSim.value
  if (!sim.traceTimeout.ok || !sim.convId) {
    showToast(sim.traceTimeout.hint || '当前事件不能模拟未定责超时')
    return
  }
  markTimeoutAbnormal(sim.convId)
  const conv = conversations.value.find((c) => c.id === sim.convId)
  if (conv) {
    const last = [...(conv.messages ?? [])].reverse().find((m) => m.kind === 'system')
    if (last && /超时异常/.test(last.text ?? '')) {
      last.text =
        '【超时异常 · 未定责】责任未确认 · 本群全员可见警告 · 催办/补材料/回写仍可继续 · 过程已写入行政存档'
    }
    const arch = [...archives.value]
      .reverse()
      .find((a) => a.matterId === conv.matterId && a.action === '超时异常')
    if (arch) {
      arch.result = '未定责超时 · 警告挂起 · 步骤仍可继续 · 供奖罚追溯'
      arch.abnormal = true
    }
    upsertJourney(conv, 'abnormal', '未定责超时 · 警告挂起 · 步骤仍可继续')
  }
  showToast('已模拟未定责超时 · 警告挂起 · 步骤仍可')
}

/** 只改当前事件绑定群的数据；不切会话、不关管理端。该群正打开则聊天即时刷新。 */
function simulateAndonEscalate() {
  const sim = adminEventSim.value
  if (!sim.hasDetail) {
    showToast(sim.escalate.hint)
    return
  }
  if (!sim.escalate.ok) {
    showToast(sim.escalate.hint)
    return
  }
  const conv = convForSelectedMatter()
  const andon = findAndon(conv)
  if (!conv || !andon) {
    showToast('该事件没有可升级的异常卡')
    return
  }
  andon.claimDueAt = Date.now() - 1000
  const ok = maybeEscalateAndon(conv, true)
  if (!ok) showToast('升级未生效')
  else republishConv(conv.id)
}

function updateAndonPolicy(partial: Partial<ImAndonPolicy>) {
  andonPolicy.value = { ...andonPolicy.value, ...partial }
}

function claimAndon() {
  const conv = activeConv.value
  if (!conv) return
  const msg = findAndonMsg(conv)
  if (!msg?.andon) return
  if (conv.lifecycle === 'closed' || conv.lifecycle === 'settling') {
    showToast('事项已清算，不能再认领')
    return
  }
  if (msg.andon.pendingOffer?.status === 'pending') {
    showToast(`转派待 ${msg.andon.pendingOffer.toName} 接应，暂不能认领`)
    return
  }
  if (msg.andon.ownerId) {
    showToast(`已由 ${msg.andon.ownerName} 认领`)
    return
  }
  const who = contactById(meId.value)?.name ?? '我'
  msg.andon.ownerId = meId.value
  msg.andon.ownerName = who
  msg.andon.claimedAt = Date.now()
  if (conv.lifecycle === 'timeout_abnormal') conv.lifecycle = 'open'
  patchAndonStatus(conv)
  const claimId = uid('imm')
  pushTimeline(conv, 'claim', '认领', who, `${msg.andon.line} 已认领`, undefined, { msgId: claimId })
  pushActorSay(conv, `已认领 · ${msg.andon.line}`, { id: claimId })
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '认领',
    actorId: meId.value,
    actorName: who,
    targets: conv.memberIds
      .filter((id) => id !== meId.value && id !== BUDDY_AI_ID)
      .map((id) => contactById(id)?.name ?? id),
    channel: 'im',
    jobPack: conv.jobPack ?? 'general',
    result: `${who} 认领 ${msg.andon.line}`,
    convId: conv.id,
  })
  showToast('已认领 · 可转派或现场确认')
}

function openAndonReassign() {
  const conv = activeConv.value
  const andon = findAndon(conv)
  if (!andon) return
  if (andon.pendingOffer?.status === 'pending') {
    showToast(`已指定 ${andon.pendingOffer.toName} · 等待对方接应`)
    return
  }
  andonReassignOpen.value = true
}

function closeAndonReassign() {
  andonReassignOpen.value = false
}

function patchOfferMsg(conv: ImConversation, offer: AndonReassignOffer) {
  const hit = conv.messages.find((m) => m.id === offer.msgId || m.reassignOffer?.id === offer.id)
  if (hit) {
    hit.reassignOffer = { ...offer }
    hit.text =
      offer.status === 'pending'
        ? `${offer.fromName} 请 ${offer.toName} 接应转派`
        : offer.status === 'accepted'
          ? `${offer.toName} 已接受转派`
          : offer.status === 'expired'
            ? `${offer.toName} 超时未接 · 本轮作废`
            : `${offer.toName} 拒绝转派：${offer.rejectReason}`
    conv.messages = [...conv.messages]
    bumpImUi()
  }
}

function reassignAndon(targetId: string) {
  const conv = activeConv.value
  if (!conv) return
  const msg = findAndonMsg(conv)
  if (!msg?.andon) return
  if (conv.lifecycle === 'closed' || conv.lifecycle === 'settling') return
  if (msg.andon.pendingOffer?.status === 'pending') {
    showToast(`已指定 ${msg.andon.pendingOffer.toName} · 等待对方接应`)
    return
  }
  const peer = contactById(targetId)
  if (!peer || targetId === BUDDY_AI_ID) {
    showToast('请选择有效成员')
    return
  }
  if (targetId === meId.value) {
    showToast('不能转派给自己')
    return
  }
  const from = contactById(meId.value)?.name ?? '我'
  const hours = Math.max(0.1, andonPolicy.value.reassignHours || andonPolicy.value.claimHours)
  const pulledIn = pullPeerIntoAndonGroup(conv, peer.id)
  const offer: AndonReassignOffer = {
    id: uid('off'),
    fromId: meId.value,
    fromName: from,
    toId: peer.id,
    toName: peer.name,
    requestedAt: Date.now(),
    dueAt: Date.now() + hours * 3600000,
    pulledIn,
    channels: ['im'],
    status: 'pending',
  }
  const offerMsgId = uid('imm')
  offer.msgId = offerMsgId
  msg.andon.pendingOffer = offer
  patchAndonStatus(conv)
  andonReassignOpen.value = false
  pushActorSay(conv, `转派给 ${peer.name}，待对方确认 · 责任先不转`)
  if (pulledIn) {
    pushMsg({
      id: uid('imm'),
      convId: conv.id,
      kind: 'system',
      fromId: BUDDY_AI_ID,
      text: `【拉人】Buddy AI 已将 @${peer.name} 拉入本异常协同群，请确认是否接应转派`,
      at: Date.now(),
      mentionIds: [peer.id],
    })
  }
  pushMsg({
    id: offerMsgId,
    convId: conv.id,
    kind: 'andon_offer',
    fromId: BUDDY_AI_ID,
    text: `@${peer.name} 请确认是否接应 ${from} 的转派`,
    at: Date.now() + 10,
    mentionIds: [peer.id],
    reassignOffer: offer,
    matterId: conv.matterId,
    matterTitle: conv.matterTitle,
  })
  pushTimeline(
    conv,
    'reassign_ask',
    '转派申请',
    from,
    pulledIn
      ? `AI 将 ${peer.name} 拉入本群并 @ 接应 · 责任未转移`
      : `本群 @${peer.name} 接应 · 责任未转移`,
    undefined,
    { msgId: offerMsgId },
  )
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '转派申请',
    actorId: meId.value,
    actorName: from,
    targets: [peer.name],
    channel: 'im',
    jobPack: conv.jobPack ?? 'general',
    result: pulledIn
      ? `已拉入本群并 @${peer.name} · 待确认`
      : `已在群内 @${peer.name} · 待确认`,
    convId: conv.id,
  })
  showToast(
    pulledIn
      ? `已拉 ${peer.name} 进群并 @ 接应 · 确认后才转移责任`
      : `已 @${peer.name} 接应 · 确认后才转移责任`,
  )
}

function urgeReassignSms(conv: ImConversation, offer: AndonReassignOffer) {
  if (offer.smsAt) return
  offer.smsAt = Date.now()
  if (!offer.channels.includes('sms')) offer.channels.push('sms')
  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'system',
    fromId: BUDDY_AI_ID,
    text: `【临近超时】转派接应将到期 · 已短信催 @${offer.toName} · 请尽快接受或拒绝`,
    at: Date.now(),
    mentionIds: [offer.toId],
  })
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '短信催办',
    actorId: 'system',
    actorName: '系统',
    targets: [offer.toName],
    channel: 'sms',
    jobPack: conv.jobPack ?? 'general',
    result: `短信：请确认是否接应「${conv.matterTitle}」转派（临近超时）`,
    convId: conv.id,
  })
  patchOfferMsg(conv, offer)
}

function timeoutReassignOffer(conv: ImConversation, offer: AndonReassignOffer) {
  if (offer.timedOut || offer.status !== 'pending') return
  if (!offer.smsAt) urgeReassignSms(conv, offer)
  offer.timedOut = true
  offer.status = 'expired'
  offer.voiceAt = Date.now()
  if (!offer.channels.includes('voice')) offer.channels.push('voice')
  const oldCard = findAndonMsg(conv)
  const andon = oldCard?.andon
  if (andon?.pendingOffer?.id === offer.id) andon.pendingOffer = undefined
  conv.lifecycle = 'timeout_abnormal'
  patchOfferMsg(conv, offer)
  const warnId = uid('imm')
  pushTimeline(
    conv,
    'escalate',
    '接应超时',
    'Buddy AI',
    `${offer.toName} 超时未接 · 节点声明 · 向认领人重发异常卡`,
    undefined,
    { msgId: warnId, tone: 'error' },
  )
  const ownerId = andon?.ownerId ?? offer.fromId
  const ownerName = andon?.ownerName ?? offer.fromName

  pushActorSay(
    conv,
    [
      `@${offer.toName} 行政警告（节点声明）`,
      `本轮转派接应已超时作废，不能再点接受。`,
      `请立即补充超时未接说明。`,
      `超时事实已记行政个人异常档；说明用于考核统计，不恢复本轮责任、不重新激活接应卡。`,
    ].join('\n'),
    { fromId: BUDDY_AI_ID, mentionIds: [offer.toId], id: warnId },
  )
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '自动提醒',
    actorId: BUDDY_AI_ID,
    actorName: 'Buddy AI',
    targets: [offer.toName],
    channel: 'im',
    jobPack: conv.jobPack ?? 'general',
    result: `主持@${offer.toName} 行政警告 · 须录入超时说明 · 个人异常档已记`,
    convId: conv.id,
    evidenceRef: `PERSON:${offer.toId}`,
  })

  const restated: AndonCardState | undefined = andon
    ? {
        ...andon,
        pendingOffer: undefined,
        superseded: false,
      }
    : undefined
  if (andon) andon.superseded = true

  pushActorSay(
    conv,
    [
      `@${ownerName} 对方未接受本轮转派，责任仍在你。`,
      `主持已重发当前异常卡，可再转派或现场确认。`,
    ].join('\n'),
    { fromId: BUDDY_AI_ID, mentionIds: [ownerId] },
  )

  if (restated) {
    const now = Date.now()
    pushMsg({
      id: uid('imm'),
      convId: conv.id,
      kind: 'andon_card',
      fromId: BUDDY_AI_ID,
      text: '异常卡 · 转派已恢复',
      matterId: conv.matterId,
      matterTitle: conv.matterTitle,
      matterStatus: restated.ownerName ? `已认领 · ${restated.ownerName}` : '待认领',
      at: now,
      andon: restated,
    })
  }
  patchAndonStatus(conv)

  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '语音外呼',
    actorId: 'system',
    actorName: '系统',
    targets: [offer.toName],
    channel: 'voice',
    jobPack: conv.jobPack ?? 'general',
    result: `外呼：转派接应已超时（本轮作废）`,
    convId: conv.id,
  })
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '超时异常',
    actorId: offer.toId,
    actorName: offer.toName,
    targets: [offer.fromName],
    channel: 'system',
    jobPack: conv.jobPack ?? 'general',
    result: `超时未接转派 · ${offer.fromName} → ${offer.toName} · 本轮作废 · 责任未转移`,
    convId: conv.id,
    abnormal: true,
    evidenceRef: `PERSON:${offer.toId}`,
  })
  upsertJourney(conv, 'abnormal', `转派超时未接 · ${offer.toName} · 可再转派`)
  autoSyncToAssistant(
    conv,
    '转派超时节点',
    `@${offer.toName} 行政警告须补说明 · @${ownerName} 未接受转派已重发异常卡`,
  )
  showToast('主持已声明超时节点 · 已向认领人重发异常卡')
  republishConv(conv.id)
}

function maybeUrgeReassign(conv: ImConversation, force = false) {
  const offer = findPendingReassignOffer(conv)
  if (!offer || offer.status !== 'pending') return false
  if (!andonPolicy.value.enabled && !force) return false
  const due = offer.dueAt || offer.requestedAt + 0.5 * 3600000
  offer.dueAt = due
  const span = Math.max(60_000, due - offer.requestedAt)
  const nearAt = offer.requestedAt + span * 0.5
  const now = Date.now()
  if (force) {
    timeoutReassignOffer(conv, offer)
    return true
  }
  if (now >= due) return false
  if (now >= nearAt) {
    urgeReassignSms(conv, offer)
    return true
  }
  return false
}

/** 只改当前事件绑定群；不跳转。该群已打开则窗口即时刷新，否则进群再看。 */
function simulateReassignTimeout(): boolean {
  const sim = adminEventSim.value
  if (!sim.hasDetail) {
    showToast(sim.reassignTimeout.hint)
    return false
  }
  const conv = convForSelectedMatter()
  if (!conv) {
    showToast('该事件没有绑定协同群')
    return false
  }
  const offer = findPendingReassignOffer(conv)
  if (!offer) {
    showToast(`「${sim.matterTitle}」当前没有待接应的转派`)
    return false
  }
  offer.dueAt = Date.now() - 1000
  timeoutReassignOffer(conv, offer)
  return offer.status === 'expired' || !!offer.timedOut
}

function isExpiredOfferAssignee(offer?: AndonReassignOffer | null) {
  return !!offer && offer.status === 'expired' && offer.toId === meId.value
}

function findOfferMsg(conv: ImConversation, offerId?: string) {
  return conv.messages.find(
    (m) =>
      m.kind === 'andon_offer' &&
      m.reassignOffer &&
      (!offerId || m.reassignOffer.id === offerId),
  )
}

function livePendingOffer(conv: ImConversation, offerId?: string) {
  const live = findPendingReassignOffer(conv)
  if (!live || live.status !== 'pending') return null
  if (offerId && live.id !== offerId) return null
  return live
}

function isAndonOfferTarget(offer?: AndonReassignOffer | null) {
  return !!offer && offer.status === 'pending' && offer.toId === meId.value
}

function acceptAndonOffer(offerId?: string) {
  const conv = activeConv.value
  if (!conv) return
  const offer = livePendingOffer(conv, offerId)
  if (!offer) {
    showToast('本轮转派已作废，不能再接受')
    return
  }
  const andon = findAndon(conv)
  if (!andon) return
  if (offer.toId !== meId.value) {
    showToast(`仅 ${offer.toName} 可接应`)
    return
  }
  offer.status = 'accepted'
  offer.decidedAt = Date.now()
  andon.ownerId = offer.toId
  andon.ownerName = offer.toName
  andon.claimedAt = Date.now()
  andon.pendingOffer = undefined
  if (conv.lifecycle === 'timeout_abnormal') conv.lifecycle = 'open'
  patchAndonStatus(conv)
  patchOfferMsg(conv, offer)
  const accId = uid('imm')
  pushTimeline(
    conv,
    'reassign',
    '接受转派',
    offer.toName,
    `责任已从 ${offer.fromName} 转到 ${offer.toName}`,
    undefined,
    { msgId: accId },
  )
  pushActorSay(conv, `已接受转派 · 我来负责，回给 ${offer.fromName}`, {
    mentionIds: [offer.fromId],
    id: accId,
  })
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '接受转派',
    actorId: offer.toId,
    actorName: offer.toName,
    targets: [offer.fromName],
    channel: 'im',
    jobPack: conv.jobPack ?? 'general',
    result: `责任转移 ${offer.fromName} → ${offer.toName}`,
    convId: conv.id,
  })
  showToast('已接应 · 你是当前责任人')
}

function openAndonReject(offerId?: string) {
  const offer = findAndon(activeConv.value)?.pendingOffer
  if (!offer || offer.status !== 'pending') return
  if (offer.toId !== meId.value) {
    showToast(`仅 ${offer.toName} 可拒绝`)
    return
  }
  if (offerId && offer.id !== offerId) return
  andonRejectReason.value = ''
  andonRejectOpen.value = true
}

function closeAndonReject() {
  andonRejectOpen.value = false
  andonRejectReason.value = ''
}

function rejectAndonOffer() {
  const conv = activeConv.value
  if (!conv) return
  const andon = findAndon(conv)
  const offer = andon?.pendingOffer
  if (!offer || offer.status !== 'pending') return
  if (offer.toId !== meId.value) {
    showToast(`仅 ${offer.toName} 可拒绝`)
    return
  }
  const reason = andonRejectReason.value.trim()
  if (reason.length < 2) {
    showToast('请填写拒绝原因')
    return
  }
  offer.status = 'rejected'
  offer.rejectReason = reason
  offer.decidedAt = Date.now()
  andon.pendingOffer = undefined
  patchAndonStatus(conv)
  patchOfferMsg(conv, offer)
  andonRejectOpen.value = false
  andonRejectReason.value = ''
  const rejId = uid('imm')
  pushTimeline(conv, 'reassign_reject', '拒绝转派', offer.toName, reason, undefined, {
    msgId: rejId,
  })
  pushActorSay(conv, `不接这单：${reason} · 责任仍在 ${offer.fromName}`, {
    mentionIds: [offer.fromId],
    id: rejId,
  })
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '拒绝转派',
    actorId: offer.toId,
    actorName: offer.toName,
    targets: [offer.fromName],
    channel: 'im',
    jobPack: conv.jobPack ?? 'general',
    result: reason,
    convId: conv.id,
  })
  showToast('已拒绝并回传发起人')
}

function openAndonTimeoutNote(offerId?: string) {
  const conv = activeConv.value
  if (!conv) return
  const msg = findOfferMsg(conv, offerId)
  const offer = msg?.reassignOffer
  if (!isExpiredOfferAssignee(offer)) {
    showToast(offer?.timeoutNote ? '已补过超时未接理由' : '仅超时未接的被指定人可补理由')
    return
  }
  if (offer!.timeoutNote) {
    showToast('已补过超时未接理由')
    return
  }
  andonTimeoutOfferId.value = offer!.id
  andonTimeoutNote.value = ''
  andonTimeoutNoteOpen.value = true
}

function closeAndonTimeoutNote() {
  andonTimeoutNoteOpen.value = false
  andonTimeoutNote.value = ''
  andonTimeoutOfferId.value = ''
}

function submitAndonTimeoutNote() {
  const conv = activeConv.value
  if (!conv) return
  const msg = findOfferMsg(conv, andonTimeoutOfferId.value)
  const offer = msg?.reassignOffer
  if (!isExpiredOfferAssignee(offer) || !offer) {
    showToast('本轮已作废，仅可补充超时未接理由')
    return
  }
  if (offer.timeoutNote) {
    showToast('已补过超时未接理由')
    return
  }
  const reason = andonTimeoutNote.value.trim()
  if (reason.length < 2) {
    showToast('请填写超时未接理由')
    return
  }
  offer.timeoutNote = reason
  offer.timeoutNoteAt = Date.now()
  patchOfferMsg(conv, offer)
  andonTimeoutNoteOpen.value = false
  andonTimeoutNote.value = ''
  const noteId = uid('imm')
  pushTimeline(conv, 'timeout_note', '补超时理由', offer.toName, reason, undefined, { msgId: noteId })
  pushActorSay(conv, `补充超时未接理由：${reason}`, { mentionIds: [offer.fromId], id: noteId })
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '补超时理由',
    actorId: offer.toId,
    actorName: offer.toName,
    targets: [offer.fromName],
    channel: 'im',
    jobPack: conv.jobPack ?? 'general',
    result: reason,
    convId: conv.id,
    evidenceRef: `PERSON:${offer.toId}`,
  })
  showToast('理由已写入行政档案 · 本轮仍作废')
}

function collectOnsiteMedia(): AndonConfirmMedia[] {
  const media: AndonConfirmMedia[] = onsiteImages.value.map((url, i) => ({
    kind: 'image' as const,
    url,
    name: `现场照片-${i + 1}.jpg`,
  }))
  if (onsiteVideoOn.value) {
    media.push({
      kind: 'video',
      url: mockVideoPosterDataUrl(),
      name: '现场短视频.mp4',
    })
  }
  return media
}

function openAndonOnsite() {
  const conv = activeConv.value
  const andon = findAndon(conv)
  if (!andon) {
    showToast('当前会话没有异常卡')
    return
  }
  if (conv?.lifecycle === 'closed' || conv?.lifecycle === 'settling') {
    showToast('事项已清算，不能现场确认')
    return
  }
  if (!andon.ownerId) {
    showToast('请先认领异常卡，再点现场确认')
    return
  }
  if (andon.confirmedAt) {
    showToast(andon.confirmKind === 'scene_abnormal' ? '现场已确认（发现异常）' : '现场已确认（情况属实）')
    return
  }
  if (andon.pendingOffer?.status === 'pending') {
    showToast(`转派待 ${andon.pendingOffer.toName} 接应 · 超时作废后或对方回绝后才能现场确认`)
    return
  }
  onsiteNote.value = ''
  onsiteImages.value = []
  onsiteVideoOn.value = false
  andonOnsiteOpen.value = true
}

function closeAndonOnsite() {
  andonOnsiteOpen.value = false
}

function addOnsiteMockImage() {
  const scenes: ImageSceneId[] = ['board', 'goods', 'whiteboard']
  const scene = scenes[onsiteImages.value.length % scenes.length]!
  onsiteImages.value = [...onsiteImages.value, mockImageDataUrl(scene)]
}

function toggleOnsiteVideo() {
  onsiteVideoOn.value = !onsiteVideoOn.value
}

function submitAndonOnsite(kind: 'matched' | 'scene_abnormal') {
  const conv = activeConv.value
  if (!conv) return
  const msg = findAndonMsg(conv)
  if (!msg?.andon) return
  if (!msg.andon.ownerId) {
    showToast('请先认领异常卡')
    return
  }
  const media = collectOnsiteMedia()
  const note = onsiteNote.value.trim()
  if (kind === 'scene_abnormal' && !media.some((m) => m.kind === 'image' || m.kind === 'video')) {
    showToast('现场异常须上传图片或视频，与人责挂钩')
    return
  }
  if (kind === 'scene_abnormal' && note.length < 2) {
    showToast('请用文字说明现场异常')
    return
  }
  const who = contactById(meId.value)?.name ?? '我'
  const summary =
    kind === 'matched'
      ? note || '情况属实 · 与异常单描述一致'
      : note
  msg.andon.confirmedAt = Date.now()
  msg.andon.confirmKind = kind
  msg.andon.confirmNote = summary
  msg.andon.confirmMedia = media
  patchAndonStatus(conv)
  andonOnsiteOpen.value = false
  const label = kind === 'matched' ? '情况属实' : '现场异常'
  const sayId = uid('imm')
  pushTimeline(conv, 'onsite', label, who, summary, undefined, {
    msgId: sayId,
    tone: kind === 'scene_abnormal' ? 'error' : undefined,
  })
  pushActorSay(
    conv,
    kind === 'matched' ? `现场确认 · 情况属实${note ? `：${note}` : ''}` : `现场确认 · 发现异常：${summary}`,
    { id: sayId },
  )
  for (const item of media) {
    if (item.kind === 'image') {
      pushMsg({
        id: uid('imm'),
        convId: conv.id,
        kind: 'image',
        fromId: meId.value,
        text: item.name,
        imageUrl: item.url,
        at: Date.now(),
      })
    } else {
      pushMsg({
        id: uid('imm'),
        convId: conv.id,
        kind: 'file',
        fromId: meId.value,
        text: item.name,
        fileName: item.name,
        fileExt: 'MP4',
        fileSize: '2.4 MB',
        at: Date.now(),
      })
    }
  }
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: kind === 'matched' ? '现场确认' : '现场异常',
    actorId: meId.value,
    actorName: who,
    targets: [msg.andon.ownerName ?? who],
    channel: 'im',
    jobPack: conv.jobPack ?? 'general',
    result: summary,
    convId: conv.id,
    abnormal: kind === 'scene_abnormal',
    evidenceRef: media[0]?.name,
  })
  if (kind === 'scene_abnormal') {
    upsertJourney(conv, 'abnormal', `现场异常确认 · ${summary.slice(0, 40)}`)
  }
  pushActorSay(
    conv,
    kind === 'matched'
      ? [
          '现场已核实：情况属实。这只说明异常单描述成立，线体问题尚未办结。',
          '请完成调拨/清障后，在任务卡点「回写」确认结果。回写成功后才会清算落库并进入解散。',
        ].join('\n')
      : [
          '现场异常已带证落档。问题未办结，群不能解散。',
          '请继续处置，再在任务卡点「回写」结案。',
        ].join('\n'),
    { fromId: BUDDY_AI_ID },
  )
  issueRewriteTaskCard(
    conv,
    kind === 'matched'
      ? '现场已核实。请填写处置结果，点这张卡上的「回写」确认。确认后才会办结并进入解散。'
      : '现场异常已取证。请继续处置后，点这张卡上的「回写」结案。',
  )
  onsiteNote.value = ''
  onsiteImages.value = []
  onsiteVideoOn.value = false
  showToast(kind === 'matched' ? '现场已核实 · 请回写结案' : '现场异常已取证 · 请回写结案')
}

function issueRewriteTaskCard(conv: ImConversation, hint: string) {
  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'task_card',
    fromId: BUDDY_AI_ID,
    text: hint,
    matterId: conv.matterId,
    matterTitle: conv.matterTitle,
    matterStatus: '待回写结案',
    at: Date.now(),
  })
}

function confirmAndonOnsite() {
  openAndonOnsite()
}

function isAiPush(conv?: ImConversation | null) {
  if (!conv) return false
  return conv.category === 'ai_push' || (!!conv.originFromAssistant && conv.kind === 'group')
}

/** 列表一级标签 */
function categoryTag(conv: ImConversation): string {
  if (conv.category === 'ai_push' || isAiPush(conv)) return 'AI推动'
  if (conv.category === 'normal_group' || (conv.kind === 'group' && !isAiPush(conv)))
    return '普通群'
  return '单聊'
}

/** AI 推动群进度标签（仅 A 类） */
function progressTag(conv: ImConversation): string {
  if (!isAiPush(conv)) return ''
  if (conv.lifecycle === 'closed') return '已办结'
  if (conv.lifecycle === 'settling' || conv.dissolvePending) return '待解散'
  const andon = findAndon(conv)
  if (andon?.pendingOffer?.status === 'pending') {
    return andon.pendingOffer.timedOut ? '接应超时' : '待接应'
  }
  if (andon && !andon.ownerId) {
    if (andon.escalated || Date.now() >= andon.claimDueAt) return '超时异常'
    return '待认领'
  }
  if (conv.lifecycle === 'timeout_abnormal') return '超时异常'
  return '进行中'
}

function dissolveRemainLabel(conv: ImConversation): string {
  if (!conv.dissolveDueAt) return ''
  const ms = conv.dissolveDueAt - Date.now()
  if (ms <= 0) return '即将自动解散'
  const h = Math.floor(ms / 3600000)
  const m = Math.floor((ms % 3600000) / 60000)
  if (h >= 24) {
    const d = Math.floor(h / 24)
    const rh = h % 24
    return rh ? `${d}天${rh}小时后解散` : `${d}天后解散`
  }
  if (h > 0) return m ? `${h}小时${m}分后解散` : `${h}小时后解散`
  return m > 0 ? `${m}分钟后解散` : '即将自动解散'
}

function findExistingByMatter(matterId: string) {
  return conversations.value.find(
    (c) => c.matterId === matterId && !c.dissolved && isAiPush(c),
  )
}

/**
 * 助理诊断卡实时态：已有推动群则改为回群，锁事/锁人跟群对齐。
 */
function resolveCollabSuggest(suggest: CollabSuggest): CollabSuggest {
  const existing = findExistingByMatter(suggest.matterId)
  if (!existing) return suggest
  const humans = existing.memberIds.filter((id) => id !== BUDDY_AI_ID)
  const keepSeedCta = suggest.actionMode === 'return' && !!suggest.ctaLabel
  const ctaLabel = keepSeedCta
    ? suggest.ctaLabel
    : existing.lifecycle === 'settling' || existing.dissolvePending
      ? '回到协同群'
      : suggest.scene === 'andon'
        ? '回到异常协同'
        : suggest.scene === 'challenge'
          ? '回到对质协同'
          : suggest.scene === 'trace'
            ? '回到追责协同'
            : '回到协同群'
  return {
    ...suggest,
    actionMode: 'return',
    returnConvId: existing.id,
    groupTitle: existing.title,
    matterTitle: existing.matterTitle || existing.title,
    stakeholderIds: humans.length ? humans : suggest.stakeholderIds,
    ctaLabel,
  }
}

/**
 * 助理建议发起沟通 → 一律 AI 推动群：
 * 成员 = Buddy AI(主持) + 当前用户 + 涉事人（哪怕只 1 个涉事人也是群）
 */
function startFromSuggest(suggest: CollabSuggest, actorJobPack: JobPack) {
  lastWarn.value = ''
  if (suggest.crossDomainWarn) {
    lastWarn.value = '跨岗位包协同：已告警记录，演示允许继续（正式环境可改授权）。'
  }

  const existing = findExistingByMatter(suggest.matterId)
  if (existing) {
    selectConv(existing.id)
    pushArchive({
      matterId: suggest.matterId,
      matterTitle: suggest.matterTitle,
      action: '催办',
      actorId: meId.value,
      actorName: contactById(meId.value)?.name ?? '我',
      targets: suggest.stakeholderIds.map((id) => contactById(id)?.name ?? id),
      channel: 'assistant',
      jobPack: actorJobPack,
      result: `事项已有协同群「${existing.title}」 · 进入已有会话`,
      convId: existing.id,
    })
    return existing.id
  }

  const humans = Array.from(
    new Set([meId.value, ...suggest.stakeholderIds.filter((id) => id !== BUDDY_AI_ID)]),
  )
  const memberIds = [BUDDY_AI_ID, ...humans]
  /** 群名真源：显式 groupTitle > 已是终态名的 matterTitle > 截断后加 AI推动（避免重复后缀） */
  const rawMatter = suggest.matterTitle.trim()
  const title =
    suggest.groupTitle?.trim() ||
    (/·\s*(AI推动|冷静期|已结案)\s*$/.test(rawMatter) ? rawMatter : `${rawMatter.slice(0, 14)} · AI推动`)

  const conv: ImConversation = {
    id: uid('im'),
    kind: 'group',
    category: 'ai_push',
    title,
    memberIds,
    members: memberIds.map((id) => ({
      contactId: id,
      role: id === BUDDY_AI_ID ? 'owner' : 'member',
      nickname: id === BUDDY_AI_ID ? '主持' : undefined,
    })),
    messages: [],
    updatedAt: Date.now(),
    unread: 0,
    matterId: suggest.matterId,
    matterTitle: title,
    jobPack: actorJobPack,
    assistantThreadId: suggest.assistantThreadId,
    originFromAssistant: true,
    originCaptureMsgId: suggest.originCaptureMsgId,
    originAssistantMsgId: suggest.originAssistantMsgId,
    originLocator: suggest.originLocator,
    lifecycle: 'open',
    flowScene: suggest.scene,
  }

  if (suggest.originCaptureMsgId && suggest.originAssistantMsgId) {
    const threadTitle = suggest.originLocator?.match(/助理「([^」]+)」/)?.[1] ?? '助理'
    const source = suggest.originLocator?.match(/数据源 ([^·]+)/)?.[1]?.trim() ?? '入诊'
    conv.originLocator = pinOrigin({
      threadTitle,
      captureMsgId: suggest.originCaptureMsgId,
      diagnoseMsgId: suggest.originAssistantMsgId,
      source,
      matterId: suggest.matterId,
      convId: conv.id,
      groupTitle: title,
    }).originLocator
    conv.originCaptureMsgId = suggest.originCaptureMsgId
    conv.originAssistantMsgId = suggest.originAssistantMsgId
  }

  const openAt = Date.now()
  const hostLine =
    suggest.scene === 'andon'
      ? '当事人已接受建议。本群由 Buddy AI 主持。下一步：认领异常卡，再现场确认；催办/回写仍走任务卡。'
      : suggest.scene === 'challenge'
        ? '当事人已接受建议。本群锁事锁人对质。我先拆双方主张并催窗口对照；AI 不改数、不代考核，口径只写在你确认的回写里。'
        : suggest.scene === 'trace'
          ? '当事人已接受建议。本群锁事锁人追责。我先摊分歧并催双方举证；AI 不改库存账、不定责，责任只写在你确认的回写里。'
          : '当事人已接受建议。本群由 Buddy AI 主持。下一步：按任务卡催办或补材料，结论须人确认后回写。'
  const openMsg: ImMessage = {
    id: uid('imm'),
    convId: conv.id,
    kind: 'ai_open',
    fromId: BUDDY_AI_ID,
    text: [
      '【AI 诊断开场 · 主持】',
      suggest.diagnosis,
      '',
      hostLine,
      '',
      `核心疑问：${suggest.question}`,
      suggest.crossDomainWarn ? '（已记录跨域告警）' : '',
    ]
      .filter(Boolean)
      .join('\n'),
    at: openAt,
    matterId: suggest.matterId,
    matterTitle: title,
    mentionIds: suggest.stakeholderIds,
    crossDomainWarn: !!suggest.crossDomainWarn,
  }
  const cardMsg: ImMessage = {
    id: uid('imm'),
    convId: conv.id,
    kind: 'task_card',
    fromId: BUDDY_AI_ID,
    text: suggest.question.slice(0, 80) || '请按卡上动作推进',
    matterId: suggest.matterId,
    matterTitle: title,
    matterStatus:
      suggest.scene === 'andon'
        ? '异常协同 · 待认领'
        : suggest.scene === 'challenge'
          ? '汇报质疑 · 待对质'
          : suggest.scene === 'trace'
            ? '直查直追 · 待定责'
            : '卡点协同 · 进行中',
    at: openAt + 500,
  }
  const andonMsg: ImMessage | null = isAndonSuggest(suggest)
    ? {
        id: uid('imm'),
        convId: conv.id,
        kind: 'andon_card',
        fromId: BUDDY_AI_ID,
        text: '异常卡 · 待认领',
        matterId: suggest.matterId,
        matterTitle: title,
        matterStatus: '待认领',
        at: openAt + 400,
        andon: defaultAndonState(suggest),
      }
    : null
  conv.messages.push(openMsg)
  if (andonMsg) conv.messages.push(andonMsg)
  conv.messages.push(cardMsg)
  const hostSplit =
    suggest.scene === 'challenge' || suggest.scene === 'trace' ? suggest.scene : null
  if (hostSplit) {
    const sidesText =
      (suggest.sides ?? [])
        .map((s) => `${s.label}${s.claim}`)
        .join('\n') || '双方主张未对齐。'
    const splitTitle = hostSplit === 'trace' ? '【分歧拆分 · 主持】' : '【对质拆分 · 主持】'
    const banLine =
      hostSplit === 'trace'
        ? 'AI 不改库存账、不定责。'
        : 'AI 不改抽检、不改入库账、不写考核分数。'
    const nextLine =
      hostSplit === 'trace'
        ? '车间先交领料/扣料凭证；仓储先交出库/库位账。对齐后由人回写责任归属。'
        : '质检先交抽检批次与窗口；仓管先交过账单与统计窗口。对齐后由人回写口径。'
    const nudgeLine =
      hostSplit === 'trace'
        ? '【主持催办】请双方在本群提交账实对照。AI 只主持，不代定责。'
        : '【主持催办】请双方在本群提交窗口对照。AI 只主持，不代判对错。'
    conv.messages.push({
      id: uid('imm'),
      convId: conv.id,
      kind: 'text',
      fromId: BUDDY_AI_ID,
      text: [splitTitle, sidesText, '', banLine, nextLine].join('\n'),
      at: openAt + 700,
      matterId: suggest.matterId,
      matterTitle: title,
      mentionIds: suggest.stakeholderIds,
      crossDomainWarn: hostSplit === 'challenge' ? true : !!suggest.crossDomainWarn,
    })
    conv.messages.push({
      id: uid('imm'),
      convId: conv.id,
      kind: 'text',
      fromId: BUDDY_AI_ID,
      text: nudgeLine,
      at: openAt + 900,
      matterId: suggest.matterId,
      matterTitle: title,
      mentionIds: suggest.stakeholderIds,
    })
  }
  conv.timeline = []
  pushTimeline(conv, 'diagnose', '诊', 'Buddy AI', suggest.diagnosis.slice(0, 80), openAt - 1000, {
    msgId: openMsg.id,
  })
  pushTimeline(conv, 'open_collab', '建通道', 'Buddy AI', `AI 推动群 · ${title}`, openAt, {
    msgId: (andonMsg ?? cardMsg).id,
  })
  if (hostSplit) {
    pushTimeline(
      conv,
      'nudge',
      '催办',
      'Buddy AI',
      hostSplit === 'trace' ? '主持已催双方提交账实对照' : '主持已催双方提交窗口对照',
      openAt + 900,
    )
  }
  conv.updatedAt = hostSplit ? openAt + 900 : openAt + 500
  conv.previewHint = previewFromMsg(conv.messages[conv.messages.length - 1] ?? cardMsg)
  conversations.value.unshift(conv)
  selectConv(conv.id)
  bridgeAlignMatterTitle(suggest.matterId, title)
  upsertJourney(conv, 'normal', 'AI 推动进行中 · 当事人已接受建议')

  pushArchive({
    matterId: suggest.matterId,
    matterTitle: title,
    action: '建群',
    actorId: BUDDY_AI_ID,
    actorName: 'Buddy AI',
    targets: humans
      .filter((id) => id !== meId.value)
      .map((id) => contactById(id)?.name ?? id),
    channel: 'assistant',
    jobPack: actorJobPack,
    result: `AI 主持推动群已创建 · ${humans.length + 1} 席（含 AI）`,
    convId: conv.id,
    evidenceRef: suggest.crossDomainWarn ? 'CROSS_DOMAIN_WARN' : undefined,
  })
  if (hostSplit) {
    pushArchive({
      matterId: suggest.matterId,
      matterTitle: title,
      action: '催办',
      actorId: BUDDY_AI_ID,
      actorName: 'Buddy AI',
      targets: humans
        .filter((id) => id !== meId.value)
        .map((id) => contactById(id)?.name ?? id),
      channel: 'im',
      jobPack: actorJobPack,
      result:
        hostSplit === 'trace'
          ? '主持催办双方提交领料/库位账实对照 · AI 不代定责'
          : '主持催办双方提交抽检/过账窗口对照 · AI 不代判',
      convId: conv.id,
    })
  }

  if (suggest.assistantThreadId) {
    autoSyncToAssistant(conv, '建群', [
      `已发起 AI 推动群「${title}」`,
      `事项：${title}`,
      `成员：Buddy AI 主持 + ${humans.map((id) => contactById(id)?.name ?? id).join('、')}`,
      `诊断：${suggest.diagnosis.slice(0, 120)}`,
      `核心疑问：${suggest.question}`,
      '状态：进行中 · AI 主持推动中',
    ].join('\n'))
  }

  bumpImUi()
  return conv.id
}

function setNickname(contactId: string, nickname: string) {
  const conv = activeConv.value
  if (!conv || conv.kind !== 'group') return
  const m = conv.members.find((x) => x.contactId === contactId)
  if (m) m.nickname = nickname.trim() || undefined
}

function dissolveGroup() {
  const conv = activeConv.value
  if (!conv || conv.kind !== 'group') return
  const owner = conv.members.find((m) => m.role === 'owner')
  if (owner && owner.contactId !== meId.value) {
    lastWarn.value = '仅群主可解散群'
    return
  }
  conv.messages.push({
    id: uid('imm'),
    convId: conv.id,
    kind: 'system',
    fromId: BUDDY_AI_ID,
    text: '群已解散 · 事项协同结束',
    at: Date.now(),
  })
  conv.updatedAt = Date.now()
  conv.previewHint = '群已解散 · 事项协同结束'
  conv.dissolved = true
  bumpImUi()
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '解散群',
    actorId: meId.value,
    actorName: contactById(meId.value)?.name ?? '我',
    targets: conv.memberIds.map((id) => contactById(id)?.name ?? id),
    channel: 'im',
    jobPack: conv.jobPack ?? 'general',
    result: '群主解散 · 行政档案保留',
    convId: conv.id,
  })
  const next = visibleConversations.value[0]
  if (next) selectConv(next.id)
  else mobileImView.value = 'list'
}

function leaveGroup() {
  const conv = activeConv.value
  if (!conv || conv.kind !== 'group') return
  conv.memberIds = conv.memberIds.filter((id) => id !== meId.value)
  conv.members = conv.members.filter((m) => m.contactId !== meId.value)
  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'system',
    fromId: BUDDY_AI_ID,
    text: `${contactById(meId.value)?.name ?? '成员'} 已退群`,
    at: Date.now(),
  })
  mobileImView.value = 'list'
  groupPanelOpen.value = false
}

/** 按部门分组的组织通讯录（不含自己） */
const orgDirectory = computed(() => {
  const q = contactSearch.value.trim().toLowerCase()
  const buckets = new Map<string, typeof contacts.value>()
  for (const c of contacts.value) {
    if (c.id === meId.value) continue
    if (q && !`${c.name}${c.dept}${c.title}`.toLowerCase().includes(q)) continue
    const list = buckets.get(c.dept) ?? []
    list.push(c)
    buckets.set(c.dept, list)
  }
  const ordered = ORG_DEPT_ORDER.filter((d) => buckets.has(d)).map((dept) => ({
    dept,
    people: buckets.get(dept)!,
  }))
  for (const [dept, people] of buckets) {
    if (!ORG_DEPT_ORDER.includes(dept as (typeof ORG_DEPT_ORDER)[number])) {
      ordered.push({ dept, people })
    }
  }
  return ordered
})

function openContacts(mode: 'dm' | 'create_group' | 'add_members') {
  contactsMode.value = mode
  contactSearch.value = ''
  contactPickIds.value = []
  contactsOpen.value = true
  closeCtx()
}

function closeContacts() {
  contactsOpen.value = false
  contactPickIds.value = []
}

function toggleContactPick(id: string) {
  const i = contactPickIds.value.indexOf(id)
  if (i >= 0) contactPickIds.value.splice(i, 1)
  else contactPickIds.value.push(id)
}

function findDmWith(contactId: string) {
  return conversations.value.find(
    (c) =>
      c.kind === 'dm' &&
      !c.dissolved &&
      c.memberIds.includes(meId.value) &&
      c.memberIds.includes(contactId) &&
      c.memberIds.length === 2,
  )
}

/**
 * 确保与联系人有单聊：已有则复用，无则建会话。
 * select=true：切到该聊（通讯录点人）；false：只建/取会话不跳转（转发选人）。
 */
function ensureDmWith(contactId: string, opts?: { select?: boolean }): string | undefined {
  if (contactId === meId.value) return
  const select = opts?.select !== false
  const hit = findDmWith(contactId)
  if (hit) {
    if (select) {
      selectConv(hit.id)
      closeContacts()
    }
    return hit.id
  }
  const peer = contactById(contactId)
  if (!peer) return
  const conv: ImConversation = {
    id: uid('im'),
    kind: 'dm',
    category: 'dm',
    title: peer.name,
    memberIds: [meId.value, contactId],
    members: [
      { contactId: meId.value, role: 'member' },
      { contactId, role: 'member' },
    ],
    messages: [
      {
        id: uid('imm'),
        convId: '',
        kind: 'system',
        fromId: BUDDY_AI_ID,
        text: `已与 ${peer.name} 建立单聊`,
        at: Date.now(),
      },
    ],
    updatedAt: Date.now(),
    unread: 0,
    jobPack: peer.jobPack,
  }
  conv.messages[0]!.convId = conv.id
  conversations.value.unshift(conv)
  bumpImUi()
  if (select) {
    selectConv(conv.id)
    closeContacts()
    showToast(`已打开与 ${peer.name} 的对话`)
  }
  return conv.id
}

/** 发起 / 进入私人单聊（通讯录入口） */
function startDmWith(contactId: string) {
  return ensureDmWith(contactId, { select: true })
}

/** 从组织多选建普通沟通群 */
function createNormalGroup(customTitle?: string) {
  const others = Array.from(new Set(contactPickIds.value.filter((id) => id !== meId.value)))
  if (!others.length) {
    showToast('请至少选择一位成员')
    return
  }
  const names = others.map((id) => contactById(id)?.name ?? id)
  const title =
    customTitle?.trim() ||
    (names.length <= 3 ? names.join('、') : `${names.slice(0, 2).join('、')}等${names.length}人`)
  const memberIds = [meId.value, ...others]
  const conv: ImConversation = {
    id: uid('im'),
    kind: 'group',
    category: 'normal_group',
    title,
    memberIds,
    members: memberIds.map((id, i) => ({
      contactId: id,
      role: i === 0 ? 'owner' : 'member',
    })),
    messages: [
      {
        id: uid('imm'),
        convId: '',
        kind: 'system',
        fromId: BUDDY_AI_ID,
        text: `${contactById(meId.value)?.name ?? '我'} 创建了群聊`,
        at: Date.now(),
      },
    ],
    updatedAt: Date.now(),
    unread: 0,
    jobPack: 'warehouse',
  }
  conv.messages[0]!.convId = conv.id
  conversations.value.unshift(conv)
  selectConv(conv.id)
  closeContacts()
  showToast('普通沟通群已创建')
  return conv.id
}

function renameGroup(title: string) {
  const conv = activeConv.value
  if (!conv || conv.kind !== 'group') return
  if (isAiPush(conv)) {
    showToast('AI 推动群名称由事项锁定，不可修改')
    return
  }
  const next = title.trim()
  if (!next) {
    showToast('群名不能为空')
    return
  }
  conv.title = next.slice(0, 30)
  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'system',
    fromId: BUDDY_AI_ID,
    text: `群名已修改为「${conv.title}」`,
    at: Date.now(),
  })
  showToast('群名已更新')
}

function addMembersToActive(ids?: string[]) {
  const conv = activeConv.value
  if (!conv || conv.kind !== 'group') return
  const addIds = (ids ?? contactPickIds.value).filter(
    (id) => id !== meId.value && !conv.memberIds.includes(id) && id !== BUDDY_AI_ID,
  )
  if (!addIds.length) {
    showToast('请选择要添加的成员')
    return
  }
  for (const id of addIds) {
    conv.memberIds.push(id)
    conv.members.push({ contactId: id, role: 'member' })
  }
  const names = addIds.map((id) => contactById(id)?.name ?? id).join('、')
  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'system',
    fromId: BUDDY_AI_ID,
    text: `${contactById(meId.value)?.name ?? '我'} 邀请 ${names} 加入群聊`,
    at: Date.now(),
  })
  closeContacts()
  showToast(`已添加 ${addIds.length} 人`)
}

function removeMember(contactId: string) {
  const conv = activeConv.value
  if (!conv || conv.kind !== 'group') return
  if (contactId === meId.value) {
    showToast('不能移除自己，请使用退群')
    return
  }
  if (contactId === BUDDY_AI_ID && isAiPush(conv)) {
    showToast('AI 主持不可移出推动群')
    return
  }
  const owner = conv.members.find((m) => m.role === 'owner')
  if (owner?.contactId === contactId) {
    showToast('不可移除群主')
    return
  }
  if (!conv.memberIds.includes(contactId)) return
  const name = contactById(contactId)?.name ?? contactId
  conv.memberIds = conv.memberIds.filter((id) => id !== contactId)
  conv.members = conv.members.filter((m) => m.contactId !== contactId)
  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'system',
    fromId: BUDDY_AI_ID,
    text: `${name} 已移出群聊`,
    at: Date.now(),
  })
  showToast(`已移出 ${name}`)
}

function confirmContactsAction() {
  if (contactsMode.value === 'create_group') createNormalGroup()
  else if (contactsMode.value === 'add_members') addMembersToActive()
}

/** 业务动作：仅 AI 推动群可用 · 关键节点自动同步助理 · 归档走办结确认 */
function recordAction(action: ArchiveAction, result?: string, channel: ArchiveChannel = 'im') {
  const conv = activeConv.value
  if (!conv) return
  if (!isAiPush(conv)) {
    showToast('事项动作仅用于 AI 推动群')
    return
  }

  // S5：回写 / 办结走确认层，不静默改账
  if (action === '结论回写') {
    openRewritePreview()
    return
  }
  if (action === '归档' || action === '办结') {
    openCloseConfirm('toolbar')
    return
  }

  if (action === '补材料') {
    const file = MOCK_UPLOAD_FILES[0]!
    pushMsg({
      id: uid('imm'),
      convId: conv.id,
      kind: 'file',
      fromId: meId.value,
      text: '补传质检材料',
      fileName: file.fileName,
      fileSize: file.fileSize,
      fileExt: file.fileExt,
      at: Date.now(),
    })
    result = result ?? `已上传 ${file.fileName}`
    pushTimeline(
      conv,
      'evidence',
      '补材料',
      contactById(meId.value)?.name ?? '我',
      result,
    )
  } else if (action === '催办') {
    result = result ?? '已通过 IM 催办相关责任人'
    pushTimeline(
      conv,
      'nudge',
      '催办',
      contactById(meId.value)?.name ?? '我',
      result,
    )
  }

  const finalResult = result ?? action
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action,
    actorId: meId.value,
    actorName: contactById(meId.value)?.name ?? '我',
    targets: conv.memberIds
      .filter((id) => id !== meId.value)
      .map((id) => contactById(id)?.name ?? id),
    channel,
    jobPack: conv.jobPack ?? 'general',
    result: finalResult,
    convId: conv.id,
    evidenceRef: action === '补材料' ? MOCK_UPLOAD_FILES[0]!.fileName : undefined,
  })

  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'system',
    fromId: BUDDY_AI_ID,
    text: `【${action}】${finalResult}`,
    at: Date.now() + 20,
  })

  // 关键节点 → AI 凝练概要自动同步原助理（不等人）；办结由 closeMatterNormal 统一同步
  if (
    isAiPush(conv) &&
    conv.assistantThreadId &&
    (action === '补材料' || action === '催办' || action === '提审')
  ) {
    autoSyncToAssistant(
      conv,
      action,
      [
        `事项：${conv.matterTitle ?? conv.title}`,
        `节点：${action}`,
        `结果：${finalResult}`,
        `协同：${conv.title}`,
        conv.lifecycle === 'timeout_abnormal'
          ? '标记：超时异常警告 · 全员可见 · 步骤仍可继续 · 已入行政存档'
          : '状态：进行中/更新中',
      ].join('\n'),
    )
  }
}

/**
 * S5 · 打开回写确认层：展示将改字段（改前→改后）
 */
function openRewritePreview() {
  const conv = activeConv.value
  if (!conv || !isAiPush(conv) || conv.lifecycle === 'closed' || conv.lifecycle === 'settling') {
    showToast(conv?.lifecycle === 'settling' ? '事项已清算 · 等待解散冷静期' : '当前会话不可回写')
    return
  }
  if (!conv.matterId) {
    showToast('未绑定事项，无法回写')
    return
  }
  const snap = bridgeGetMatterSnapshot(conv.matterId)
  const fromLabel = snap?.statusLabel ?? '未知'
  const fromEvidence = snap?.evidence ?? '（无证据）'
  const conclusion =
    lastRewriteConclusion.value[conv.id] ??
    buildRewriteConclusion(conv, fromEvidence)
  const evidence = `协同回写 · ${conclusion}`
  const toLabel = '执行中'
  rewritePreview.value = {
    convId: conv.id,
    matterId: conv.matterId,
    matterTitle: conv.matterTitle ?? snap?.title ?? conv.title,
    conclusion,
    evidence,
    fromStatusLabel: fromLabel,
    toStatusLabel: toLabel,
    changes: [
      { field: '状态', from: fromLabel, to: toLabel },
      { field: '证据/结论', from: fromEvidence.slice(0, 56), to: evidence.slice(0, 56) },
    ],
  }
}

function buildRewriteConclusion(conv: ImConversation, fromEvidence: string) {
  if (conv.flowScene === 'challenge' || /对质/.test(conv.title ?? '')) {
    return '抽检窗口与过账窗口对齐后完成率按 88% 披露；考核引用本条档案，不按 96% 报奖。'
  }
  if (conv.flowScene === 'trace' || /追责|领料断链|直查/.test(conv.title ?? '')) {
    return '责任归属：出库账未及时扣减 · 仓储张仓管认责并补做出库过账；车间领料凭证有效。'
  }
  const lastHuman = [...conv.messages]
    .reverse()
    .find((m) => m.kind === 'text' && m.fromId !== BUDDY_AI_ID)
  const hint = lastHuman?.text?.slice(0, 40)
  return (
    hint ||
    `沟通结论：${conv.matterTitle ?? conv.title} 已对齐，原缺口「${fromEvidence.slice(0, 28)}」可关闭`
  )
}

function cancelRewritePreview() {
  rewritePreview.value = null
}

/**
 * S5′ · 确认回写 → 清算落库 → AI 发解散预告（冷静期，默认 24h）
 * 不立即散群；期间有交流则从最后一次重计；可人工立即解散
 */
function confirmRewrite() {
  const draft = rewritePreview.value
  if (!draft) return
  const conv = conversations.value.find((c) => c.id === draft.convId)
  if (!conv || !isAiPush(conv) || conv.lifecycle === 'closed' || conv.lifecycle === 'settling') {
    rewritePreview.value = null
    return
  }

  const conclusion = draft.conclusion.trim() || draft.evidence
  const evidence = draft.evidence.trim() || `协同回写 · ${conclusion}`
  const applied = bridgeApplyMatterRewrite(draft.matterId, {
    status: 'running',
    evidence,
    outcome: `协同已回写 · ${conclusion.slice(0, 40)}`,
  })

  lastRewriteConclusion.value = {
    ...lastRewriteConclusion.value,
    [conv.id]: conclusion,
  }

  pushTimeline(
    conv,
    'rewrite',
    '回写',
    contactById(meId.value)?.name ?? '我',
    evidence,
  )

  pushArchive({
    matterId: draft.matterId,
    matterTitle: draft.matterTitle,
    action: '结论回写',
    actorId: meId.value,
    actorName: contactById(meId.value)?.name ?? '我',
    targets: conv.memberIds
      .filter((id) => id !== meId.value)
      .map((id) => contactById(id)?.name ?? id),
    channel: 'im',
    jobPack: conv.jobPack ?? 'general',
    result: evidence,
    convId: conv.id,
  })

  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'task_card',
    fromId: BUDDY_AI_ID,
    text: evidence,
    matterId: draft.matterId,
    matterTitle: draft.matterTitle,
    matterStatus: applied ? '已回写 · 清算中' : '已回写（工作记录未挂接）',
    at: Date.now(),
  })

  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'system',
    fromId: BUDDY_AI_ID,
    text: `【结论回写】${evidence}`,
    at: Date.now() + 10,
  })

  if (conv.assistantThreadId) {
    autoSyncToAssistant(
      conv,
      '结论回写',
      [
        `事项：${draft.matterTitle}`,
        `节点：结论回写`,
        `结果：${evidence}`,
        `变更：${draft.fromStatusLabel} → ${draft.toStatusLabel}`,
        `协同：${conv.title}`,
      ].join('\n'),
    )
  }

  rewritePreview.value = null
  // 回写确认 = 拿到结果 → AI 自动清算并进入解散冷静期
  settleMatterAndScheduleDissolve(conv.id, conclusion)
}

/**
 * 事项清算落库 + 解散预告（不立即散群）
 */
function settleMatterAndScheduleDissolve(convId: string, conclusion: string) {
  const conv = conversations.value.find((c) => c.id === convId)
  if (!conv || !isAiPush(conv)) return
  if (conv.lifecycle === 'closed') return

  const now = Date.now()
  if (conv.matterId) {
    bridgeApplyMatterDone(conv.matterId, `正常办结 · ${conclusion}`)
  }

  pushTimeline(conv, 'close', '办结', 'Buddy AI', conclusion)
  const jy = upsertJourney(conv, 'normal', conclusion, now)
  if (jy) {
    jy.settleMode = 'auto'
    jy.settledByName = 'Buddy AI'
    jy.settledById = BUDDY_AI_ID
  }

  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '办结',
    actorId: BUDDY_AI_ID,
    actorName: 'Buddy AI',
    targets: conv.memberIds.map((id) => contactById(id)?.name ?? id),
    channel: 'system',
    jobPack: conv.jobPack ?? 'general',
    result: `自动办结 · Buddy AI · 清算落库 · ${conclusion}`,
    convId: conv.id,
  })

  /** 先进入冷静期再发消息，避免 pushMsg 落盘时仍是 open */
  conv.lifecycle = 'settling'
  conv.settleConclusion = conclusion
  scheduleDissolve(conv, now)

  if (conv.matterId) {
    pushMsg({
      id: uid('imm'),
      convId: conv.id,
      kind: 'task_card',
      fromId: BUDDY_AI_ID,
      text: `正常办结 · ${conclusion}`,
      matterId: conv.matterId,
      matterTitle: conv.matterTitle,
      matterStatus: '已完成',
      at: now + 15,
    })
  }

  const hours = dissolvePolicy.value.coolDownHours
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '解散预告',
    actorId: BUDDY_AI_ID,
    actorName: 'Buddy AI',
    targets: conv.memberIds.map((id) => contactById(id)?.name ?? id),
    channel: 'system',
    jobPack: conv.jobPack ?? 'general',
    result: `冷静期 ${hours}h · 到期自动解散 · 有交流则重计`,
    convId: conv.id,
  })

  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'dissolve_notice',
    fromId: BUDDY_AI_ID,
    text: conclusion,
    matterId: conv.matterId,
    matterTitle: conv.matterTitle,
    matterStatus: `冷静期 ${hours} 小时 · 有交流将重计`,
    at: now + 30,
  })

  if (conv.assistantThreadId) {
    autoSyncToAssistant(
      conv,
      '办结',
      [
        `事项：${conv.matterTitle ?? conv.title}`,
        `结论：${conclusion}`,
        `结局：已清算落库 · 协同群进入解散冷静期（${hours}h）`,
      ].join('\n'),
    )
  }

  showToast(`事项已办结 · ${hours}小时后自动解散（有交流将重计）`)
}

function scheduleDissolve(conv: ImConversation, fromAt: number) {
  if (!dissolvePolicy.value.enabled) {
    conv.dissolvePending = false
    conv.dissolveDueAt = undefined
    return
  }
  const ms = Math.max(0, dissolvePolicy.value.coolDownHours) * 3600 * 1000
  conv.dissolvePending = true
  conv.dissolveNoticeAt = Date.now()
  conv.dissolveDueAt = fromAt + ms
}

function rescheduleDissolve(conv: ImConversation, fromAt: number, notify: boolean) {
  if (!conv.dissolvePending || conv.lifecycle !== 'settling') return
  const prevDue = conv.dissolveDueAt ?? 0
  scheduleDissolve(conv, fromAt)
  // 同毫秒连发时 fromAt+cycle 可能等于 prevDue，重计必须严格推后（否则冷静期「有交流重计」形同未生效）
  if ((conv.dissolveDueAt ?? 0) <= prevDue) {
    conv.dissolveDueAt = prevDue + 1
  }
  if (notify) {
    const hours = dissolvePolicy.value.coolDownHours
    pushMsg({
      id: uid('imm'),
      convId: conv.id,
      kind: 'system',
      fromId: BUDDY_AI_ID,
      text: `【解散冷静期重置】检测到新交流 · 自此刻起重新计算 ${hours} 小时后解散`,
      at: fromAt + 1,
    })
  }
}

function updateDissolvePolicy(patch: Partial<ImDissolvePolicy>) {
  dissolvePolicy.value = { ...dissolvePolicy.value, ...patch }
  // 已在冷静期的会话按新周期重计（从 lastActive）
  if (patch.coolDownHours != null) {
    for (const c of conversations.value) {
      if (c.dissolvePending && c.lifecycle === 'settling' && !c.dissolved) {
        scheduleDissolve(c, c.lastActiveAt ?? c.updatedAt)
      }
    }
  }
}

/**
 * 扫描冷静期到期 → 自动解散（Mock 时钟 / 管理端「模拟到期」）
 */
function runDissolveTick() {
  const now = Date.now()
  let n = 0
  for (const c of [...conversations.value]) {
    if (!c.dissolvePending || c.dissolved || c.lifecycle !== 'settling') continue
    if (c.dissolveDueAt != null && c.dissolveDueAt <= now) {
      finalizeDissolve(c.id, c.settleConclusion ?? '事项已办结', 'auto')
      n++
    }
  }
  if (n) showToast(`已自动解散 ${n} 个协同群`)
  else showToast('暂无到期需解散的群')
  return n
}

/**
 * 指定 convId：脚本自测仍可直打该群。
 * 管理端无参：只解散当前事件详情绑定的那一个群。
 */
function simulateDissolveDue(convId?: string) {
  if (!convId) {
    const sim = adminEventSim.value
    if (!sim.hasDetail || !sim.dissolveDue.ok) {
      showToast(sim.dissolveDue.hint)
      return 0
    }
    const conv = convForSelectedMatter()
    if (!conv) {
      showToast('该事件没有绑定协同群')
      return 0
    }
    conv.dissolveDueAt = Date.now() - 1000
    finalizeDissolve(conv.id, conv.settleConclusion ?? '事项已办结', 'auto')
    return 1
  }
  const list = conversations.value.filter((c) => c.id === convId)
  for (const c of list) {
    c.dissolveDueAt = Date.now() - 1000
  }
  return runDissolveTick()
}

/**
 * S5 · 打开「立即解散」确认（人工）
 */
function openCloseConfirm(source: 'suggest' | 'toolbar' = 'suggest') {
  const conv = activeConv.value
  if (!conv || !isAiPush(conv) || conv.lifecycle === 'closed') {
    showToast('当前会话不可解散')
    return
  }
  if (conv.lifecycle === 'open' || conv.lifecycle === 'timeout_abnormal') {
    showToast('请先在任务卡点「回写」确认结论，再解散')
    return
  }
  const conclusion =
    conv.settleConclusion ??
    lastRewriteConclusion.value[conv.id] ??
    conv.lastSyncBrief?.split('\n').find((l) => l.includes('结果：') || l.includes('结论：'))?.replace(/^.*?[：:]/, '') ??
    `${conv.matterTitle ?? conv.title} 已闭环`
  closeConfirm.value = {
    convId: conv.id,
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    conclusion: conclusion.trim(),
    willDissolve: conv.kind === 'group',
    source,
  }
}

function cancelCloseConfirm() {
  closeConfirm.value = null
}

/**
 * 人工立即办结解散
 */
function confirmCloseAndDissolve() {
  const draft = closeConfirm.value
  if (!draft) return
  const conv = conversations.value.find((c) => c.id === draft.convId)
  closeConfirm.value = null
  if (!conv || !isAiPush(conv) || conv.lifecycle === 'closed') return
  if (conv.lifecycle !== 'settling') {
    showToast('请先在任务卡点「回写」确认结论，再解散')
    return
  }

  const conclusion = draft.conclusion.trim() || '事项已办结归档'
  finalizeDissolve(conv.id, conclusion, 'manual')
}

function deferCloseSuggest() {
  showToast('冷静期内群仍保留 · 到期将自动解散')
}

/**
 * 真正解散通道 · mode 写入档案
 */
function finalizeDissolve(convId: string, conclusion: string, mode: DissolveMode) {
  const conv = conversations.value.find((c) => c.id === convId)
  if (!conv || !isAiPush(conv)) return
  if (conv.lifecycle === 'closed' && conv.dissolved) return

  const now = Date.now()
  conv.lifecycle = 'closed'
  conv.dissolvePending = false
  conv.dissolveDueAt = undefined
  const jy = upsertJourney(conv, 'normal', conclusion, now)
  const whoManual = contactById(meId.value)?.name ?? '我'
  if (jy) {
    jy.dissolveMode = mode
    jy.dissolvedByName = mode === 'auto' ? '系统' : whoManual
    if (mode === 'manual') {
      // 人工点解散：若尚无办结归因，记为人工办结
      if (!jy.settleMode) {
        jy.settleMode = 'manual'
        jy.settledByName = whoManual
        jy.settledById = meId.value
      }
    }
  }

  const modeLabel = mode === 'auto' ? '自动解散' : '人工解散'
  const actorName = mode === 'auto' ? '系统' : whoManual
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '解散群',
    actorId: mode === 'auto' ? 'system' : meId.value,
    actorName,
    targets: conv.memberIds.map((id) => contactById(id)?.name ?? id),
    channel: 'system',
    jobPack: conv.jobPack ?? 'general',
    result:
      mode === 'manual'
        ? `${modeLabel} · 操作人 ${whoManual} · 事结群散 · ${conclusion}`
        : `${modeLabel} · 事结群散 · ${conclusion}`,
    convId: conv.id,
  })

  if (conv.kind === 'group' && !conv.dissolved) {
    /** 先置 dissolved 再 pushMsg，避免 localStorage 落盘成「已 closed 但未解散」 */
    conv.dissolved = true
    pushMsg({
      id: uid('imm'),
      convId: conv.id,
      kind: 'system',
      fromId: BUDDY_AI_ID,
      text: `【${modeLabel}】事项已闭环 · 场景群已解散（事结群散）`,
      at: now,
    })
  } else if (conv.kind === 'dm') {
    pushMsg({
      id: uid('imm'),
      convId: conv.id,
      kind: 'system',
      fromId: BUDDY_AI_ID,
      text: `【${modeLabel}】事项已闭环 · 单聊保留备查`,
      at: now,
    })
  }

  if (conv.assistantThreadId) {
    autoSyncToAssistant(
      conv,
      '解散群',
      [
        `事项：${conv.matterTitle ?? conv.title}`,
        `结论：${conclusion}`,
        `结局：${modeLabel} · 普通行程已落档`,
      ].join('\n'),
    )
  }

  if (conv.dissolved && activeConvId.value === conv.id) {
    const next = visibleConversations.value[0]
    if (next) selectConv(next.id)
    else mobileImView.value = 'list'
  }
  showToast(mode === 'auto' ? '已自动解散协同群' : '已人工解散协同群')
}

/** @deprecated 兼容旧调用 → 人工立即解散清算 */
function closeMatterNormal(convId: string, conclusion: string) {
  const conv = conversations.value.find((c) => c.id === convId)
  if (!conv) return
  if (conv.lifecycle !== 'settling') {
    showToast('请先在任务卡点「回写」确认结论，再解散')
    return
  }
  finalizeDissolve(convId, conclusion, 'manual')
}

function autoSyncToAssistant(conv: ImConversation, action: string, brief: string) {
  if (!conv.assistantThreadId || !conv.matterId) return
  const loc = conv.originLocator
    ? `定位：${conv.originLocator}`
    : `定位：助理 ${conv.assistantThreadId} · 事项 ${conv.matterId}`
  const pin =
    conv.originCaptureMsgId || conv.originAssistantMsgId
      ? `入诊 #${conv.originCaptureMsgId ?? '—'} · 诊断 #${conv.originAssistantMsgId ?? '—'}`
      : ''
  const full = [`【IM→助理 · 自动同步 · ${action}】`, brief, loc, pin].filter(Boolean).join('\n')
  conv.lastSyncBrief = full
  conv.lastSyncAt = Date.now()
  pushArchive({
    matterId: conv.matterId,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '同步助理',
    actorId: BUDDY_AI_ID,
    actorName: 'Buddy AI',
    targets: [conv.assistantThreadId],
    channel: 'assistant',
    jobPack: conv.jobPack ?? 'general',
    result: full.slice(0, 120),
    convId: conv.id,
  })
  bridgeAutoSync({
    convId: conv.id,
    convTitle: conv.title,
    matterId: conv.matterId,
    matterTitle: conv.matterTitle ?? conv.title,
    assistantThreadId: conv.assistantThreadId,
    action,
    brief: full,
    ts: Date.now(),
    originAssistantMsgId: conv.originAssistantMsgId,
    originCaptureMsgId: conv.originCaptureMsgId,
    originLocator: conv.originLocator,
  })
}

/** 只回原助理线程并定位问题入诊 */
function returnToAssistant() {
  const conv = activeConv.value
  if (!isAiPush(conv) || !conv?.assistantThreadId) {
    showToast('仅 AI 推动群可回到原助理')
    return
  }
  bridgeOpenAssistantOnly(conv.assistantThreadId, conv.originAssistantMsgId)
  showToast(conv.originLocator ? `已定位问题源头` : '已回到原助理对话')
}

/** 带核心信息问助理：起因/过程/结果 */
function askAssistantWithCore() {
  const conv = activeConv.value
  if (!isAiPush(conv) || !conv?.assistantThreadId || !conv.matterId) {
    showToast('仅 AI 推动群可带回核心信息')
    return
  }
  const brief = buildCoreBrief(conv)
  bridgeOpenAssistantWithBrief({
    convId: conv.id,
    convTitle: conv.title,
    matterId: conv.matterId,
    matterTitle: conv.matterTitle ?? conv.title,
    assistantThreadId: conv.assistantThreadId,
    action: '带回问询',
    brief,
    ts: Date.now(),
    askIntent: '请根据下列群协同核心信息，说明这件事的起因、过程与当前结论/缺口，并给出下一步建议。',
    originAssistantMsgId: conv.originAssistantMsgId,
    originCaptureMsgId: conv.originCaptureMsgId,
    originLocator: conv.originLocator,
  })
  showToast('已同步事件状态到助理 · 已锚定问题源头')
}

function buildCoreBrief(conv: ImConversation) {
  const human = conv.messages.filter((m) => m.kind !== 'system').slice(-6)
  const lines = human.map((m) => {
    const who = displayName(conv, m.fromId)
    if (m.kind === 'file') return `· ${who}：[文件] ${m.fileName}`
    if (m.kind === 'image') return `· ${who}：[图片] ${m.text}`
    if (m.kind === 'task_card') return `· ${who}：[任务卡] ${m.matterTitle} / ${m.matterStatus ?? ''}`
    if (m.kind === 'ai_open') return `· Buddy AI：${m.text.slice(0, 80)}`
    return `· ${who}：${m.text.slice(0, 80)}`
  })
  return [
    conv.originLocator ? `定位：${conv.originLocator}` : '',
    conv.originCaptureMsgId || conv.originAssistantMsgId
      ? `入诊 #${conv.originCaptureMsgId ?? '—'} · 诊断 #${conv.originAssistantMsgId ?? '—'}`
      : '',
    `工作记录：${conv.matterTitle ?? conv.title}`,
    `协同群：${conv.title}（${conv.kind === 'group' ? '群' : '单聊'}）`,
    `生命周期：${conv.lifecycle ?? 'open'}`,
    `建群初衷对齐：${isAiPush(conv) ? '助理 AI 发起并主持' : '人工'}`,
    '—— 近期关键对话 ——',
    ...lines,
    conv.lastSyncBrief ? `—— 最近自动同步 ——\n${conv.lastSyncBrief}` : '',
  ]
    .filter(Boolean)
    .join('\n')
}

/**
 * 超时/异常：协同侧醒目警告（全员可见）+ 行政侧过程存档（统计/奖罚）
 * 不掐断执行 —— 催办 / 补材料 / 回写 / 办结仍可继续；群不解散
 * opts.problem：场景文案；默认中性「卡点超时」（非默认「超 SLA」；S4/S6 调用方再改写）
 */
function markTimeoutAbnormal(convId?: string, opts?: { problem?: string; systemText?: string }) {
  const conv = conversations.value.find((c) => c.id === (convId ?? activeConvId.value))
  if (!conv || !isAiPush(conv)) {
    showToast('仅 AI 推动群可标记超时异常')
    return
  }
  if (conv.lifecycle === 'closed' || conv.lifecycle === 'settling') {
    showToast('事项已清算，不能再标超时异常')
    return
  }
  conv.dissolvePending = false
  conv.dissolveDueAt = undefined
  conv.lifecycle = 'timeout_abnormal'
  const now = Date.now()
  const problem = opts?.problem ?? '卡点超时 · 警告中 · 步骤仍可继续'
  upsertJourney(conv, 'abnormal', problem)

  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'system',
    fromId: BUDDY_AI_ID,
    text:
      opts?.systemText ??
      '【超时异常】卡点未消 · 本群全员可见警告 · 催办/补材料/回写仍可继续 · 过程已写入行政存档（锁事锁人锁问题锁卡点）',
    at: now,
  })
  pushArchive({
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    action: '超时异常',
    actorId: 'system',
    actorName: '系统',
    targets: conv.memberIds.map((id) => contactById(id)?.name ?? id),
    channel: 'system',
    jobPack: conv.jobPack ?? 'general',
    result: problem,
    convId: conv.id,
    abnormal: true,
    evidenceRef: 'ADMIN_ABNORMAL',
  })
  autoSyncToAssistant(
    conv,
    '超时异常',
    [
      `事项：${conv.matterTitle ?? conv.title}`,
      `问题：${problem}`,
      '协同：超时异常警告 · 全员可见',
      '行政：过程已存档 · 供统计/奖罚',
      '执行：步骤不掐断',
    ].join('\n'),
  )
  showToast('已标超时异常 · 全员可见 · 步骤仍可继续')
}

function upsertJourney(
  conv: ImConversation,
  level: 'normal' | 'abnormal',
  conclusion: string,
  closedAt?: number,
) {
  // 按会话或事项命中，避免办结后行程「写了但列表对不上」
  const existing =
    journeys.value.find((j) => j.convId === conv.id) ??
    (conv.matterId
      ? journeys.value.find((j) => j.matterId === conv.matterId)
      : undefined)
  const stakeholders = conv.memberIds
    .filter((id) => id !== BUDDY_AI_ID)
    .map((id) => contactById(id)?.name ?? id)
  const problem =
    level === 'abnormal'
      ? conclusion
      : existing?.problem ||
        conv.messages.find((m) => m.kind === 'ai_open')?.text.slice(0, 60) ||
        conv.matterTitle ||
        ''
  const processBrief =
    conv.messages
      .filter(
        (m) =>
          m.kind === 'system' ||
          m.kind === 'ai_open' ||
          m.kind === 'dissolve_notice' ||
          m.kind === 'close_suggest',
      )
      .slice(-5)
      .map((m) => {
        if (m.kind === 'ai_open') return '诊开场'
        if (m.kind === 'dissolve_notice') return '解散预告'
        const t = m.text.replace(/\n/g, ' ')
        const hit = t.match(/【([^】]+)】/)
        return hit?.[1]?.slice(0, 8) ?? t.slice(0, 10)
      })
      .join(' → ') ||
    existing?.processBrief ||
    '见动作时间线'

  if (existing) {
    existing.level = level
    existing.conclusion = conclusion
    existing.processBrief = processBrief
    existing.stakeholders = stakeholders.length ? stakeholders : existing.stakeholders
    existing.problem = problem
    existing.convId = conv.id
    existing.convTitle = conv.title
    existing.matterTitle = conv.matterTitle ?? existing.matterTitle
    if (closedAt) existing.closedAt = closedAt
    if (level === 'abnormal') {
      existing.bottleneckTags = Array.from(
        new Set([...(existing.bottleneckTags || []), 'SLA超时', '未闭环']),
      )
      existing.closedAt = undefined
    } else if (closedAt) {
      existing.bottleneckTags = Array.from(
        new Set([
          ...(existing.bottleneckTags || []).filter((t) => t !== '未闭环' && t !== 'SLA超时'),
          '已闭环',
        ]),
      )
    }
    return existing
  }
  const row = {
    id: uid('jy'),
    matterId: conv.matterId ?? conv.id,
    matterTitle: conv.matterTitle ?? conv.title,
    convId: conv.id,
    convTitle: conv.title,
    assistantThreadId: conv.assistantThreadId,
    level,
    startedAt: conv.messages[0]?.at ?? Date.now(),
    closedAt: level === 'normal' ? closedAt : undefined,
    stakeholders,
    problem,
    processBrief,
    conclusion,
    bottleneckTags:
      level === 'abnormal' ? ['SLA超时', '未闭环'] : closedAt ? ['已闭环'] : ['进行中'],
    jobPack: conv.jobPack ?? 'general',
  }
  journeys.value.unshift(row)
  return row
}

function openForward(text: string, matterId?: string, matterTitle?: string) {
  contactSearch.value = ''
  forwardPayload.value = { text, matterId, matterTitle }
  forwardOpen.value = true
  closeCtx()
}

function clonePlain<T>(v: T): T {
  // Vue reactive proxy 不能 structuredClone；先 toRaw 再 JSON 深拷
  return JSON.parse(JSON.stringify(toRaw(v))) as T
}

function openForwardMessages(msgs: ImMessage[]) {
  if (!msgs.length) return
  const ordered = [...msgs].sort((a, b) => a.at - b.at)
  const label =
    ordered.length === 1
      ? summariseMsg(ordered[0]!)
      : `[聊天记录] ${ordered.length} 条消息`
  contactSearch.value = ''
  forwardPayload.value = {
    text: label,
    messages: ordered.map((m) => clonePlain(m)),
    matterId: ordered.find((m) => m.matterId)?.matterId,
    matterTitle: ordered.find((m) => m.matterTitle)?.matterTitle,
  }
  forwardOpen.value = true
  closeCtx()
}

function summariseMsg(m: ImMessage) {
  if (m.kind === 'file') return `[文件] ${m.fileName ?? m.text}`
  if (m.kind === 'image') return `[图片] ${m.text}`
  if (m.kind === 'task_card') return `[任务卡] ${m.matterTitle ?? m.text}`
  if (m.kind === 'andon_card') return `[异常卡] ${m.andon?.line ?? m.matterTitle ?? m.text}`
  if (m.kind === 'andon_offer') return `[转派] ${m.text}`
  if (m.kind === 'close_suggest') return `[建议办结] ${m.matterTitle ?? m.text.slice(0, 24)}`
  if (m.kind === 'dissolve_notice') return `[解散预告] ${m.matterTitle ?? m.text.slice(0, 24)}`
  if (m.kind === 'voice_call_summary')
    return `[语音摘要] ${m.callSummary?.peerName ?? ''} · ${m.callSummary?.durationSec ?? 0}s`
  if (m.kind === 'chat_record') return `[聊天记录] ${m.recordCount ?? 0} 条`
  return m.text.slice(0, 40)
}

function cloneForForward(src: ImMessage, targetId: string, at: number, cross: boolean): ImMessage {
  const kind: ImMessage['kind'] =
    src.kind === 'ai_open' ||
    src.kind === 'system' ||
    src.kind === 'close_suggest' ||
    src.kind === 'dissolve_notice'
      ? 'text'
      : src.kind === 'chat_record'
        ? 'text'
        : src.kind
  return {
    id: uid('imm'),
    convId: targetId,
    kind,
    fromId: meId.value,
    text:
      src.kind === 'ai_open'
        ? src.text.replace(/^【AI 诊断开场】\s*/, '')
        : src.kind === 'close_suggest' || src.kind === 'dissolve_notice'
          ? summariseMsg(src)
          : src.kind === 'chat_record'
            ? summariseMsg(src)
            : src.text,
    at,
    matterId: src.matterId,
    matterTitle: src.matterTitle,
    matterStatus: src.matterStatus,
    imageUrl: src.imageUrl,
    fileName: src.fileName,
    fileSize: src.fileSize,
    fileExt: src.fileExt,
    mentionIds: src.mentionIds,
    crossDomainWarn: cross || !!src.crossDomainWarn,
    forwarded: true,
    andon: src.andon ? { ...src.andon } : undefined,
  }
}

/** 把选中消息压成「角色：内容」行，供合并转发包内预览 */
function buildRecordLines(source: ImConversation | undefined, msgs: ImMessage[]): ImRecordLine[] {
  return msgs.map((m) => {
    const fromName =
      m.fromId === BUDDY_AI_ID
        ? 'Buddy AI'
        : source
          ? displayName(source, m.fromId)
          : (contactById(m.fromId)?.name ?? m.fromId)
    let text = summariseMsg(m)
    if (m.kind === 'text' || m.kind === 'ai_open') {
      text = (m.kind === 'ai_open' ? m.text.replace(/^【AI 诊断开场】\s*/, '') : m.text).slice(0, 80)
    }
    return {
      fromName,
      fromId: m.fromId,
      kind: m.kind === 'ai_open' || m.kind === 'system' ? 'text' : m.kind,
      text,
      imageUrl: m.imageUrl,
      fileName: m.fileName,
      matterTitle: m.matterTitle,
    }
  })
}

/**
 * 转发写入目标会话：
 * - 多条 → 微信式「合并转发」：只发一张聊天记录包（角色+内容一眼可辨），不铺开
 * - 单条 → 原样一条写入（与微信一致）
 */
/**
 * 转发给通讯录联系人：无单聊则先建，再写入；不跳转当前会话。
 */
function confirmForwardToContact(contactId: string, actorJobPack: JobPack) {
  if (!forwardPayload.value) return
  if (contactId === meId.value) {
    showToast('不能转发给自己')
    return
  }
  const peer = contactById(contactId)
  if (!peer) {
    showToast('联系人不存在')
    return
  }
  const id = ensureDmWith(contactId, { select: false })
  if (!id) {
    showToast('无法建立单聊')
    return
  }
  if (id === activeConvId.value) {
    showToast('不能转发给当前会话')
    return
  }
  confirmForward(id, actorJobPack)
}

function confirmForward(targetConvId: string, actorJobPack: JobPack) {
  const payload = forwardPayload.value
  const source = activeConv.value
  const target = conversations.value.find((c) => c.id === targetConvId && !c.dissolved)
  if (!payload || !target) return
  if (target.id === activeConvId.value) {
    showToast('不能转发给当前会话')
    return
  }

  const cross =
    !!payload.matterId &&
    !!target.jobPack &&
    target.jobPack !== actorJobPack &&
    target.jobPack !== 'general'

  const base = Date.now()
  const pack = payload.messages?.length
    ? payload.messages
    : ([
        {
          id: uid('imm'),
          convId: target.id,
          kind: payload.matterId ? 'task_card' : 'text',
          fromId: meId.value,
          text: payload.text,
          at: base,
          matterId: payload.matterId,
          matterTitle: payload.matterTitle,
          matterStatus: payload.matterId ? '转发任务卡' : undefined,
        } satisfies ImMessage,
      ] as ImMessage[])

  if (pack.length > 1) {
    const lines = buildRecordLines(source, pack)
    const preview = lines
      .slice(0, 4)
      .map((l) => `${l.fromName}：${l.text}`)
      .join('\n')
    pushMsg({
      id: uid('imm'),
      convId: target.id,
      kind: 'chat_record',
      fromId: meId.value,
      text: preview,
      at: base,
      recordCount: pack.length,
      recordFrom: source?.title,
      recordItems: lines,
      forwarded: true,
      matterId: payload.matterId,
      matterTitle: payload.matterTitle,
      crossDomainWarn: cross,
    })
  } else {
    const only = pack[0]!
    pushMsg(cloneForForward(only, target.id, base, cross))
  }

  if (source && source.id !== target.id) {
    pushMsg({
      id: uid('imm'),
      convId: source.id,
      kind: 'system',
      fromId: BUDDY_AI_ID,
      text:
        pack.length > 1
          ? `已合并转发 ${pack.length} 条聊天记录给「${target.title}」`
          : `已转发消息给「${target.title}」`,
      at: base + 40,
    })
  }

  if (cross) lastWarn.value = '跨岗位包转发已告警并记入行政档案'

  pushArchive({
    matterId: payload.matterId ?? target.matterId ?? target.id,
    matterTitle: payload.matterTitle ?? target.matterTitle ?? target.title,
    action: '转发',
    actorId: meId.value,
    actorName: contactById(meId.value)?.name ?? '我',
    targets: [target.title],
    channel: 'im',
    jobPack: actorJobPack,
    result: cross
      ? `合并转发 ${pack.length} 条至「${target.title}」（跨域告警）`
      : pack.length > 1
        ? `合并转发 ${pack.length} 条聊天记录至「${target.title}」`
        : `已转发至「${target.title}」`,
    convId: target.id,
    evidenceRef: cross ? 'CROSS_DOMAIN_WARN' : `FWD×${pack.length}`,
  })

  forwardOpen.value = false
  forwardPayload.value = null
  exitSelectMode()
  // 留在当前会话；目标会话未读+预览由 pushMsg 刷新，列表即时可见
  showToast(pack.length > 1 ? `已合并转发 ${pack.length} 条` : '已转发')
}

function openCtxMenu(msgId: string, x: number, y: number) {
  if (selectMode.value) return
  const m = activeConv.value?.messages.find((x) => x.id === msgId)
  if (!m || m.kind === 'system') return
  ctxMenu.value = { msgId, x, y }
}

function ctxForward() {
  const id = ctxMenu.value?.msgId
  const m = activeConv.value?.messages.find((x) => x.id === id)
  closeCtx()
  if (m) openForwardMessages([m])
}

function ctxCopy() {
  const id = ctxMenu.value?.msgId
  const m = activeConv.value?.messages.find((x) => x.id === id)
  closeCtx()
  if (!m) return
  const text =
    m.kind === 'file'
      ? m.fileName ?? m.text
      : m.kind === 'task_card'
        ? `${m.matterTitle ?? ''}\n${m.text}`
        : m.text
  try {
    void navigator.clipboard?.writeText(text)
  } catch {
    /* ignore */
  }
  showToast('已复制')
}

function ctxEnterSelect() {
  const id = ctxMenu.value?.msgId
  closeCtx()
  selectMode.value = true
  selectedMsgIds.value = id ? [id] : []
}

function exitSelectMode() {
  selectMode.value = false
  selectedMsgIds.value = []
}

function toggleSelect(msgId: string) {
  const m = activeConv.value?.messages.find((x) => x.id === msgId)
  if (!m || m.kind === 'system') return
  const i = selectedMsgIds.value.indexOf(msgId)
  if (i >= 0) selectedMsgIds.value.splice(i, 1)
  else selectedMsgIds.value.push(msgId)
}

function forwardSelected() {
  const ids = selectedMsgIds.value
  if (!ids.length) {
    showToast('请先选择要转发的消息')
    return
  }
  const msgs = (activeConv.value?.messages ?? []).filter((m) => ids.includes(m.id))
  if (!msgs.length) {
    showToast('选中的消息无效，请重选')
    return
  }
  openForwardMessages(msgs)
  // 确保面板打开（微信式发送给）
  forwardOpen.value = true
}

function copySelected() {
  const msgs = (activeConv.value?.messages ?? []).filter((m) =>
    selectedMsgIds.value.includes(m.id),
  )
  if (!msgs.length) return
  const text = msgs.map((m) => summariseMsg(m)).join('\n')
  try {
    void navigator.clipboard?.writeText(text)
  } catch {
    /* ignore */
  }
  showToast(`已复制 ${msgs.length} 条`)
}

function deleteSelected() {
  const conv = activeConv.value
  if (!conv || !selectedMsgIds.value.length) return
  const set = new Set(selectedMsgIds.value)
  conv.messages = conv.messages.filter((m) => !set.has(m.id) || m.kind === 'system')
  bumpImUi()
  showToast('已删除')
  exitSelectMode()
}

/** S6 · 策略卡上协同群状态文案（有群≠可挂 SLA） */
function slaBoundGroupLabel(matterId: string) {
  const conv = findExistingByMatter(matterId)
  if (!conv) return '无协同群'
  if (conv.lifecycle === 'timeout_abnormal') return `有协同群 · 已挂起「${conv.title}」`
  if (conv.lifecycle === 'settling' || conv.dissolvePending) return `有协同群 · 冷静期「${conv.title}」`
  if (conv.lifecycle === 'closed') return `有协同群 · 已结案「${conv.title}」`
  return `有协同群「${conv.title}」`
}

/**
 * S6 · 节点 SLA 模拟到期催办（P2）：只打策略绑定事项，禁止 activeConv。
 * 有群且 open → 挂起并切到该群；冷静期/已结有群 → 只写档并明示，绝不走「无群」分支。
 */
function runSlaTick(policyId: string) {
  const p = slaPolicies.value.find((x) => x.id === policyId)
  if (!p) return
  if (!p.enabled) {
    showToast('该执行周期策略未启用')
    return
  }
  const matterId = p.boundMatterId
  const conv = findExistingByMatter(matterId)
  /** 档案/toast 用群名或策略绑定名，三名同词 */
  const matterTitle = conv?.matterTitle || conv?.title || p.boundMatterTitle
  if (conv && (conv.matterTitle || conv.title) && p.boundMatterTitle !== matterTitle) {
    p.boundMatterTitle = matterTitle
  }
  const targets = p.targetNames?.length ? [...p.targetNames] : ['责任人']
  const jobPack = p.jobPack ?? 'warehouse'
  const live =
    conv &&
    !conv.dissolved &&
    (conv.lifecycle === 'open' || conv.lifecycle === 'timeout_abnormal')
      ? conv
      : undefined
  /** 有群但已清算：禁止误入「无群催办」改行程 */
  const blocked = !!conv && !live

  if (p.autoRemind) {
    pushArchive({
      matterId,
      matterTitle,
      action: '自动提醒',
      actorId: 'system',
      actorName: '系统',
      targets,
      channel: 'system',
      jobPack,
      result: blocked
        ? `节点「${p.nodeLabel}」超 ${p.cycleHours}h · 站内提醒 · 群已${progressTag(conv!) || conv!.lifecycle}不可再挂 SLA`
        : `节点「${p.nodeLabel}」超 ${p.cycleHours}h · 站内自动提醒`,
      convId: conv?.id,
    })
  }
  if (p.autoSuggestGroup) {
    pushArchive({
      matterId,
      matterTitle,
      action: '建群',
      actorId: 'system',
      actorName: '系统',
      targets,
      channel: 'system',
      jobPack,
      result: live
        ? `SLA 超时 · 未新建 · 已有协同群「${live.title}」`
        : blocked
          ? `SLA · 未新建 · 群「${conv!.title}」已清算，不再提示建群`
          : 'SLA 提示建群（未自动建群）· 请当事人在助理接受建议',
      convId: conv?.id,
    })
  }
  if (p.smsUrge) {
    pushArchive({
      matterId,
      matterTitle,
      action: '短信催办',
      actorId: 'system',
      actorName: '系统',
      targets,
      channel: 'sms',
      jobPack,
      result: `【模拟】短信已发：节点「${p.nodeLabel}」超时请尽快处理「${matterTitle}」`,
      convId: conv?.id,
    })
  }
  if (p.voiceUrge) {
    pushArchive({
      matterId,
      matterTitle,
      action: '语音外呼',
      actorId: 'system',
      actorName: '系统',
      targets,
      channel: 'voice',
      jobPack,
      result: `【模拟】AI 语音外呼已接通 · 节点「${p.nodeLabel}」超时提醒 · ${matterTitle}`,
      convId: conv?.id,
    })
  }

  const slaProblem = `节点「${p.nodeLabel}」超 SLA · 警告挂起 · 步骤仍可继续`
  if (live?.lifecycle === 'open') {
    if (p.autoRemind) {
      pushMsg({
        id: uid('imm'),
        convId: live.id,
        kind: 'system',
        fromId: BUDDY_AI_ID,
        text: `【自动提醒】节点「${p.nodeLabel}」已超 SLA · 站内催办已发`,
        at: Date.now(),
      })
    }
    markTimeoutAbnormal(live.id, {
      problem: slaProblem,
      systemText: `【超时异常 · 节点 SLA】节点「${p.nodeLabel}」超期 · 本群全员可见警告 · 催办/补材料/回写仍可继续 · 过程已写入行政存档`,
    })
    selectConv(live.id)
    republishConv(live.id)
    mobileImView.value = 'chat'
  } else if (live?.lifecycle === 'timeout_abnormal') {
    if (p.autoRemind) {
      pushMsg({
        id: uid('imm'),
        convId: live.id,
        kind: 'system',
        fromId: BUDDY_AI_ID,
        text: `【自动提醒】节点「${p.nodeLabel}」仍超 SLA · 再次站内催办（群已挂起，不重复标超时）`,
        at: Date.now(),
      })
    }
    selectConv(live.id)
    republishConv(live.id)
    mobileImView.value = 'chat'
  } else if (blocked) {
    selectConv(conv!.id)
    openMatterCase(matterId)
    p.lastTickAt = Date.now()
    showToast(
      `「${conv!.title}」在${progressTag(conv!) || '清算中'} · 档案已记催办 · 不能再挂节点 SLA 超时`,
    )
    return
  } else {
    const jy = journeys.value.find((j) => j.matterId === matterId)
    if (jy) {
      const tags = new Set([...(jy.bottleneckTags || []), 'SLA催办', '待接受建群'])
      jy.bottleneckTags = [...tags]
      jy.problem = jy.problem?.includes('SLA') ? jy.problem : `${jy.problem} · 节点超 SLA`
      jy.processBrief = `${jy.processBrief} → SLA 到期催办（未建群）`
    }
    bridgeAutoSync({
      convId: `none:${matterId}`,
      convTitle: matterTitle,
      matterId,
      matterTitle,
      assistantThreadId: p.assistantThreadId,
      action: '自动提醒',
      brief: [
        `【节点 SLA · 自动提醒】`,
        `事项：${matterTitle}`,
        `节点「${p.nodeLabel}」已超 ${p.cycleHours}h`,
        '尚无协同群 · 建议在助理接受建群建议后继续催办',
      ].join('\n'),
      ts: Date.now(),
    })
    pushArchive({
      matterId,
      matterTitle,
      action: '同步助理',
      actorId: BUDDY_AI_ID,
      actorName: 'Buddy AI',
      targets: [p.assistantThreadId],
      channel: 'assistant',
      jobPack,
      result: `SLA 提醒已同步助理「${p.assistantThreadId}」· ${matterTitle}`,
    })
  }

  p.lastTickAt = Date.now()
  openMatterCase(matterId)
  if (live) {
    showToast(`已挂起「${live.title}」节点 SLA · 回沟通或点「打开协同群」可见警告`)
  } else {
    showToast(`已对「${matterTitle}」模拟到期催办（尚无群 · 见事件档案）`)
  }
}

function updateSla(id: string, patch: Partial<SlaPolicy>) {
  const p = slaPolicies.value.find((x) => x.id === id)
  if (!p) return
  Object.assign(p, patch)
}

/** S6 · D7′ 客管：某事项上节点 SLA 触达条数（提醒/提示建群/短信/语音） */
function countSlaTouches(matterId: string) {
  return archives.value.filter((a) => {
    if (a.matterId !== matterId) return false
    if (a.action === '自动提醒' || a.action === '短信催办' || a.action === '语音外呼') return true
    return a.action === '建群' && /SLA/.test(a.result ?? '')
  }).length
}

function formatSlaLastTick(ts?: number) {
  if (!ts) return '尚未模拟催办'
  const d = new Date(ts)
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  const ss = String(d.getSeconds()).padStart(2, '0')
  return `上次催办 ${hh}:${mm}:${ss}`
}

function openRecordDetail(m: ImMessage) {
  if (m.kind !== 'chat_record') return
  recordDetail.value = m
}

function closeRecordDetail() {
  recordDetail.value = null
}

/** —— 1v1 实时语音通话 · Mock —— */
const voiceCall = ref<VoiceCallSession | null>(null)
let callTickTimer: ReturnType<typeof setInterval> | null = null
let callScriptTimer: ReturnType<typeof setInterval> | null = null
let callScriptIdx = 0

function clearCallTimers() {
  if (callTickTimer != null) {
    clearInterval(callTickTimer)
    callTickTimer = null
  }
  if (callScriptTimer != null) {
    clearInterval(callScriptTimer)
    callScriptTimer = null
  }
}

function dmPeer(conv: ImConversation) {
  return conv.memberIds.find((id) => id !== meId.value) ?? null
}

const canStartVoiceCall = computed(() => {
  const c = activeConv.value
  return !!c && c.kind === 'dm' && !c.dissolved && !!dmPeer(c)
})

/** 按对方身份生成演示对白脚本 */
function buildCallScript(peerId: string, peerName: string): Omit<VoiceCallLine, 'id' | 'at'>[] {
  const me = contactById(meId.value)?.name ?? '我'
  if (peerId === 'c-zhao' || peerName.includes('质检')) {
    return [
      { fromId: meId.value, fromName: me, text: '赵工，A-17 质检末页还差什么？' },
      { fromId: peerId, fromName: peerName, text: '外观页我补了，尺寸页还在扫，大概二十分钟。' },
      { fromId: meId.value, fromName: me, text: '陈主管卡着审批，你这边齐了我马上催他。' },
      { fromId: peerId, fromName: peerName, text: '好，齐了我微信你，别等系统。' },
      { fromId: meId.value, fromName: me, text: '行，那 B-09 隔离库位你定 Q-隔离-03 可以吗？' },
      { fromId: peerId, fromName: peerName, text: '可以，单号用 QI-B09-031。' },
    ]
  }
  if (peerName.includes('陈') || peerId === 'c-chen') {
    return [
      { fromId: meId.value, fromName: me, text: '陈主管，A-17 入库审批还卡着，材料差不多齐了。' },
      { fromId: peerId, fromName: peerName, text: '质检末页到了我就签，你把单号发群里。' },
      { fromId: meId.value, fromName: me, text: '好，赵工说二十分钟内补齐。' },
      { fromId: peerId, fromName: peerName, text: '收到，别拖到下班。' },
    ]
  }
  return [
    { fromId: meId.value, fromName: me, text: `${peerName}，我打电话对齐一下手头事项。` },
    { fromId: peerId, fromName: peerName, text: '你说，我这边听着。' },
    { fromId: meId.value, fromName: me, text: '关键卡点我稍后把结论发你，先口头对齐。' },
    { fromId: peerId, fromName: peerName, text: '行，有结论群里同步一声。' },
  ]
}

function buildSummaryFromLines(
  peerId: string,
  peerName: string,
  durationSec: number,
  lines: VoiceCallLine[],
): VoiceCallSummary {
  const points: string[] = []
  const todos: string[] = []
  const blob = lines.map((l) => l.text).join(' ')
  if (/质检|末页|尺寸/.test(blob)) {
    points.push('质检末页 / 尺寸页仍在补齐，约二十分钟内完成')
    todos.push('质检齐套后催办陈主管审批')
  }
  if (/隔离|QI-B09|Q-隔离/.test(blob)) {
    points.push('B-09 隔离库位暂定 Q-隔离-03，单号 QI-B09-031')
    todos.push('回复助理确认隔离库位与质检单号')
  }
  if (/审批|签/.test(blob)) {
    points.push('审批方可在材料齐套后签字，要求今日内闭环')
  }
  if (!points.length) {
    points.push(`与 ${peerName} 完成口头对齐`)
    points.push('关键结论待整理后同步到会话')
  }
  if (!todos.length) todos.push('如需落档，请保留本摘要卡')

  return {
    peerId,
    peerName,
    durationSec: Math.max(1, durationSec),
    points,
    todos,
    pendingKeep: true,
    transcript: lines.map((l) => ({ ...l })),
  }
}

function startVoiceCall() {
  const conv = activeConv.value
  if (!conv || conv.kind !== 'dm' || conv.dissolved) {
    showToast('语音通话仅支持单聊')
    return
  }
  if (voiceCall.value) {
    showToast('已有通话进行中')
    return
  }
  const peerId = dmPeer(conv)
  if (!peerId) {
    showToast('找不到通话对方')
    return
  }
  const peer = contactById(peerId)
  const peerName = peer?.name ?? conv.title
  closeAttachPanel()
  closeCtx()
  callScriptIdx = 0
  voiceCall.value = {
    convId: conv.id,
    peerId,
    peerName,
    phase: 'ringing',
    startedAt: Date.now(),
    elapsedSec: 0,
    lines: [],
    muted: false,
    speakerOn: true,
  }

  globalThis.setTimeout(() => {
    const sess = voiceCall.value
    if (!sess || sess.phase !== 'ringing') return
    sess.phase = 'connected'
    sess.connectedAt = Date.now()
    const script = buildCallScript(peerId, peerName)

    callTickTimer = setInterval(() => {
      const s = voiceCall.value
      if (!s || s.phase !== 'connected') return
      s.elapsedSec += 1
    }, 1000)

    const pushNext = () => {
      const s = voiceCall.value
      if (!s || s.phase !== 'connected') return
      if (callScriptIdx >= script.length) return
      const row = script[callScriptIdx]!
      callScriptIdx += 1
      s.lines.push({
        id: uid('vcl'),
        fromId: row.fromId,
        fromName: row.fromName,
        text: row.text,
        at: Date.now(),
      })
    }
    pushNext()
    callScriptTimer = setInterval(pushNext, 2800)
  }, 1400)
}

function toggleCallMute() {
  if (voiceCall.value) voiceCall.value.muted = !voiceCall.value.muted
}

function toggleCallSpeaker() {
  if (voiceCall.value) voiceCall.value.speakerOn = !voiceCall.value.speakerOn
}

function hangUpVoiceCall() {
  const sess = voiceCall.value
  if (!sess) return
  clearCallTimers()
  sess.phase = 'wrapping'
  const duration = sess.elapsedSec || Math.max(1, Math.round((Date.now() - (sess.connectedAt ?? sess.startedAt)) / 1000))
  const summary = buildSummaryFromLines(sess.peerId, sess.peerName, duration, sess.lines)
  const conv = conversations.value.find((c) => c.id === sess.convId)
  voiceCall.value = null
  if (!conv) return

  pushMsg({
    id: uid('imm'),
    convId: conv.id,
    kind: 'voice_call_summary',
    fromId: BUDDY_AI_ID,
    text: `与 ${summary.peerName} 的语音通话摘要（${summary.durationSec}″）`,
    at: Date.now(),
    callSummary: summary,
  })
  showToast('通话已结束 · 请确认是否保留摘要')
}

function cancelVoiceCall() {
  if (!voiceCall.value) return
  clearCallTimers()
  voiceCall.value = null
  showToast('已取消呼叫')
}

function keepCallSummary(msgId: string) {
  for (const c of conversations.value) {
    const m = c.messages.find((x) => x.id === msgId)
    if (m?.callSummary) {
      m.callSummary.pendingKeep = false
      c.previewHint = previewFromMsg(m)
      c.updatedAt = Date.now()
      showToast('已保留通话摘要')
      return
    }
  }
}

function discardCallSummary(msgId: string) {
  for (const c of conversations.value) {
    const idx = c.messages.findIndex((x) => x.id === msgId)
    if (idx >= 0 && c.messages[idx]?.kind === 'voice_call_summary') {
      c.messages.splice(idx, 1)
      const last = c.messages[c.messages.length - 1]
      c.previewHint = last ? previewFromMsg(last) : c.previewHint
      c.updatedAt = Date.now()
      showToast('已丢弃摘要')
      return
    }
  }
}

export const imStore = {
  contacts,
  conversations,
  imUiRev,
  applyImSync,
  liveMessages,
  focusImMsgId,
  focusImNonce,
  jumpToTimeline,
  timelineTone,
  awaitingRewrite,
  activeConvId,
  activeConv,
  visibleConversations,
  forwardTargets,
  unreadTotal,
  hasMentionAlert,
  readReceiptSplit,
  shouldShowReadReceipt,
  imDraft,
  archives,
  journeys,
  abnormalJourneys,
  matterCases,
  matterCaseStats,
  filteredMatterCases,
  matterCaseQuery,
  matterCaseStatusFilter,
  matterCaseTypeFilter,
  selectedMatterId,
  selectedMatterCase,
  selectedMatterActions,
  selectedMatterJourney,
  adminEventSim,
  syncAdminMatterFromActiveConv,
  openMatterCase,
  closeMatterCase,
  setMatterCaseStatusFilter,
  setMatterCaseTypeFilter,
  formatCaseTime,
  slaPolicies,
  dissolvePolicy,
  updateDissolvePolicy,
  andonPolicy,
  updateAndonPolicy,
  andonReassignOpen,
  andonRejectOpen,
  andonRejectReason,
  andonTimeoutNoteOpen,
  andonTimeoutNote,
  andonOnsiteOpen,
  onsiteNote,
  onsiteImages,
  onsiteVideoOn,
  findAndon,
  canAndonCardActions,
  andonReassignTargets,
  claimAndon,
  openAndonReassign,
  closeAndonReassign,
  reassignAndon,
  isInAndonGroup,
  simulateReassignTimeout,
  isAndonOfferTarget,
  acceptAndonOffer,
  openAndonReject,
  closeAndonReject,
  rejectAndonOffer,
  isExpiredOfferAssignee,
  openAndonTimeoutNote,
  closeAndonTimeoutNote,
  submitAndonTimeoutNote,
  confirmAndonOnsite,
  closeAndonOnsite,
  addOnsiteMockImage,
  toggleOnsiteVideo,
  submitAndonOnsite,
  simulateAndonEscalate,
  runDissolveTick,
  simulateDissolveDue,
  dissolveRemainLabel,
  mobileImView,
  groupPanelOpen,
  contactsOpen,
  contactsMode,
  contactSearch,
  contactPickIds,
  orgDirectory,
  forwardOpen,
  forwardPayload,
  recordDetail,
  lastWarn,
  meId,
  attachPanelOpen,
  attachSheetView,
  ctxMenu,
  selectMode,
  selectedMsgIds,
  selectedCount,
  toast,
  rewritePreview,
  closeConfirm,
  BUDDY_AI_ID,
  MOCK_UPLOAD_FILES,
  MOCK_UPLOAD_IMAGES,
  contactById,
  displayName,
  isAiPush,
  categoryTag,
  canMatterCardActions,
  liveTaskCard,
  progressTag,
  selectConv,
  backToList,
  sendText,
  pushActorSay,
  sendMockFile,
  sendMockImage,
  openAttachPanel,
  closeAttachPanel,
  toggleAttachPanel,
  pickAttachCamera,
  pickAttachAlbum,
  pickAttachFile,
  pickAttachFileQuick,
  openWorkRecordAttach,
  sendWorkRecordCard,
  findExistingByMatter,
  resolveCollabSuggest,
  startFromSuggest,
  setNickname,
  dissolveGroup,
  leaveGroup,
  openContacts,
  closeContacts,
  toggleContactPick,
  startDmWith,
  ensureDmWith,
  createNormalGroup,
  renameGroup,
  addMembersToActive,
  removeMember,
  confirmContactsAction,
  recordAction,
  openRewritePreview,
  cancelRewritePreview,
  confirmRewrite,
  openCloseConfirm,
  cancelCloseConfirm,
  confirmCloseAndDissolve,
  deferCloseSuggest,
  settleMatterAndScheduleDissolve,
  finalizeDissolve,
  returnToAssistant,
  askAssistantWithCore,
  closeMatterNormal,
  markTimeoutAbnormal,
  simulateTraceTimeout,
  openRecordDetail,
  closeRecordDetail,
  openForward,
  openForwardMessages,
  confirmForward,
  confirmForwardToContact,
  openCtxMenu,
  closeCtx,
  ctxForward,
  ctxCopy,
  ctxEnterSelect,
  exitSelectMode,
  toggleSelect,
  forwardSelected,
  copySelected,
  deleteSelected,
  showToast,
  runSlaTick,
  slaBoundGroupLabel,
  updateSla,
  countSlaTouches,
  formatSlaLastTick,
  summariseMsg,
  buildCoreBrief,
  voiceCall,
  canStartVoiceCall,
  startVoiceCall,
  hangUpVoiceCall,
  cancelVoiceCall,
  toggleCallMute,
  toggleCallSpeaker,
  keepCallSummary,
  discardCallSummary,
}
