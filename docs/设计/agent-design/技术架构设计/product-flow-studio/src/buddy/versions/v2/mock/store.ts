/**
 * Buddy 第二版 Mock 状态
 * 硬边界：岗位包 = 系统域隔离（仓储 WMS / 车间 MES / 财务 / 行政 OA / 通用）
 * 会话 · 工作记录 · SOP · 资产 均按 jobPack 隔离，互不可见
 */
import { computed, ref } from 'vue'
import { DEFAULT_ACTIVE_THREAD_ID, DEFAULT_THREAD_BY_JOB, SEED_THREADS } from './demo-threads'
import { DAY_MS } from './demo-time'
import { mockImageDataUrl } from './demo-media'
import type { ImageSceneId } from './demo-media'

export type { ImageSceneId } from './demo-media'
import {
  SEED_TASKS,
  TASK_STATUS_LABEL,
  deptForJob,
  personForJob,
  taskNeedsMyAction,
  taskNeedsOthersCollab,
} from './tasks'
import type {
  AccountKind,
  AdminTab,
  AssetItem,
  BizConfigPhase,
  ChatMessage,
  CollabSuggest,
  DateRangePreset,
  JobPack,
  MainPane,
  MobileTab,
  ObserveScope,
  OrgRole,
  SideNavKey,
  SopChip,
  TaskInstance,
  TaskStatus,
  Thread,
  VendorTicket,
} from './types'
import { imStore } from './im'
import { registerImAssistantBridge } from './im/bridge'

const SOP_BY_JOB: Record<JobPack, SopChip[]> = {
  general: [
    { id: 'g1', label: '写纪要', intent: '帮我整理今天的会议纪要，并列出待办。' },
    { id: 'g2', label: '找资料', intent: '帮我在资料库里找上周的项目周报。' },
    { id: 'g3', label: '排日程', intent: '帮我安排明天下午的评审会议。' },
  ],
  admin_oa: [
    { id: 'o1', label: '请假申请', intent: '我要提交请假申请，请按 OA 流程引导我。' },
    { id: 'o2', label: '用章申请', intent: '我要发起用章申请，请引导填写并提交。' },
    { id: 'o3', label: '会议纪要', intent: '帮我生成会议纪要并抄送相关同事。' },
  ],
  finance: [
    { id: 'f1', label: '对账', intent: '帮我对本月应付账款，标出差异项。' },
    { id: 'f2', label: '发票核验', intent: '请引导我完成发票核验与入账。' },
    { id: 'f3', label: '报销单', intent: '我要提交报销单，请按财务流程引导。' },
  ],
  workshop: [
    { id: 'w1', label: '报工', intent: '我要按工单报工，请引导选择工单并录入数量。' },
    { id: 'w2', label: '异常上报', intent: '产线出现异常，请按 MES 异常流程引导我上报。' },
    { id: 'w3', label: '质检录入', intent: '我要录入质检结果，请引导完成。' },
  ],
  warehouse: [
    { id: 'h1', label: '入库', intent: '我要办理入库，请按 WMS 入库 SOP 引导我。' },
    { id: 'h2', label: '出库', intent: '我要办理出库，请引导核对单据并过账。' },
    { id: 'h3', label: '盘点', intent: '开始库位盘点，请引导扫描与差异处理。' },
  ],
}

function uid(prefix: string) {
  return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`
}

function seedThread(enterprise: boolean, pack: JobPack = jobPack.value): Thread {
  const t = Date.now()
  const tip = enterprise
    ? '打字、语音、拍照都可以。说「办入库」或拍单据/现场，我来解析并引导完成。也可问「我卡着的审批」——企业账号可从侧栏打开「工作记录」。没有 ERP 菜单。'
    : '打字、语音、拍照都可以。会说话就能办事儿，会拍照也能办事儿。进度直接问我就行。没有 ERP 菜单。'
  return {
    id: 'th-welcome',
    title: '新会话',
    updatedAt: t,
    jobPack: pack,
    messages: [
      {
        id: 'm0',
        role: 'assistant',
        text: tip,
        at: t,
      },
    ],
  }
}

const accountKind = ref<AccountKind>('enterprise')
/** 企业组织角色（普通用户忽略） */
const orgRole = ref<OrgRole>('employee')
const jobPack = ref<JobPack>('warehouse')
const threads = ref<Thread[]>(SEED_THREADS.map((t) => ({ ...t, messages: t.messages.map((m) => ({ ...m })) })))
const activeThreadId = ref(DEFAULT_ACTIVE_THREAD_ID)
const draft = ref('')
/** 「已是新对话」轻提示（输入区上方，约 1.6s 淡出） */
const newThreadHint = ref('')
let newThreadHintTimer: number | null = null
/** 手机侧滑抽屉（图1 形态） */
const mobileDrawerOpen = ref(false)
const showAssets = ref(false)
const assetTab = ref<'project' | 'knowledge' | 'skill'>('project')
const sideNavKey = ref<SideNavKey>('assistant')
/** 手机端底栏：与 PC 主面板双向同步 */
const mobileTab = ref<MobileTab>('chat')
const adminOpen = ref(false)
const adminTab = ref<AdminTab>('biz-config')
const bizPhase = ref<BizConfigPhase>('idle')
const bizDraft = ref('')
const bizLog = ref<string[]>([])
const vendorTickets = ref<VendorTicket[]>([
  {
    id: 'vt-1',
    title: '金蝶 mock Pack · discover 字段补齐',
    status: 'in_dev',
    at: Date.now() - 2 * DAY_MS,
  },
])
const unread = ref(3)

const mainPane = ref<MainPane>('chat')
const observeScope = ref<ObserveScope>('self')
/** 高管公司视野下钻：公司 → 部门 → 个人 */
const drillDept = ref<string | null>(null)
const drillPerson = ref<string | null>(null)
/** 日期范围：会话摘要默认今日；观测页可切历史 */
const dateRange = ref<DateRangePreset>('today')
const customFrom = ref('')
const customTo = ref('')
/** 工作记录状态筛选 · PC / 手机共用 */
const statusFilter = ref<TaskStatus | 'all'>('all')
/** 工作记录快速检索（标题 / 证据 / 发起人 / 单号） */
const taskSearchQuery = ref('')
const tasks = ref<TaskInstance[]>(SEED_TASKS.map((t) => ({ ...t })))
const selectedTaskId = ref<string | null>(null)
/** 从工作记录回到会话时高亮定位的消息 */
const focusMessageId = ref<string | null>(null)

function startOfDay(ts: number) {
  const d = new Date(ts)
  d.setHours(0, 0, 0, 0)
  return d.getTime()
}

function endOfDay(ts: number) {
  const d = new Date(ts)
  d.setHours(23, 59, 59, 999)
  return d.getTime()
}

function parseYmd(ymd: string): number | null {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(ymd)) return null
  const t = new Date(`${ymd}T00:00:00`).getTime()
  return Number.isNaN(t) ? null : t
}

/** 当前日期筛选的起止（含端点） */
function dateBounds(now = Date.now()): { from: number; to: number } | null {
  const today0 = startOfDay(now)
  const preset = dateRange.value
  if (preset === 'today') return { from: today0, to: endOfDay(now) }
  if (preset === '7d') return { from: today0 - 6 * DAY_MS, to: endOfDay(now) }
  if (preset === '30d') return { from: today0 - 29 * DAY_MS, to: endOfDay(now) }
  if (preset === 'all') return null
  const from = parseYmd(customFrom.value)
  const toRaw = parseYmd(customTo.value)
  if (from == null || toRaw == null) return { from: today0, to: endOfDay(now) }
  return { from, to: endOfDay(toRaw) }
}

function inDateRange(t: TaskInstance, bounds: { from: number; to: number } | null) {
  if (!bounds) return true
  return t.updatedAt >= bounds.from && t.updatedAt <= bounds.to
}

const DATE_RANGE_LABEL: Record<DateRangePreset, string> = {
  today: '今日',
  '7d': '近 7 天',
  '30d': '近 30 天',
  all: '全部历史',
  custom: '自定义',
}

const assets: AssetItem[] = [
  { id: 'p1', title: '今日仓储闭环', kind: 'project', jobPack: 'warehouse' },
  { id: 'p2', title: '华通五金 A-17 到货', kind: 'project', jobPack: 'warehouse' },
  { id: 'k1', title: 'WMS 入库 SOP v3', kind: 'knowledge', jobPack: 'warehouse' },
  { id: 'k2', title: '审批双签规则（仓管）', kind: 'knowledge', jobPack: 'warehouse' },
  { id: 's1', title: 'WMS·入库策略', kind: 'skill', jobPack: 'warehouse' },
  { id: 's2', title: 'WMS·出库策略', kind: 'skill', jobPack: 'warehouse' },
  { id: 'pw1', title: '产线异常协同', kind: 'project', jobPack: 'workshop' },
  { id: 'kw1', title: 'MES 报工 SOP', kind: 'knowledge', jobPack: 'workshop' },
  { id: 'sw1', title: 'MES·报工策略', kind: 'skill', jobPack: 'workshop' },
  { id: 'sw2', title: 'MES·异常上报', kind: 'skill', jobPack: 'workshop' },
  { id: 'pf1', title: '九月应付清账', kind: 'project', jobPack: 'finance' },
  { id: 'kf1', title: '报销发票核验说明', kind: 'knowledge', jobPack: 'finance' },
  { id: 'sf1', title: '财务·对账策略', kind: 'skill', jobPack: 'finance' },
  { id: 'pa1', title: '验厂接待准备', kind: 'project', jobPack: 'admin_oa' },
  { id: 'ka1', title: 'OA 请假流程', kind: 'knowledge', jobPack: 'admin_oa' },
  { id: 'sa1', title: 'OA·审批策略', kind: 'skill', jobPack: 'admin_oa' },
  { id: 'pg1', title: '评审纪要归档', kind: 'project', jobPack: 'general' },
  { id: 'kg1', title: '会议纪要模板', kind: 'knowledge', jobPack: 'general' },
  { id: 'sg1', title: '通用·日程助手', kind: 'skill', jobPack: 'general' },
]

const activeThread = computed(
  () => threads.value.find((t) => t.id === activeThreadId.value) ?? threads.value[0]!,
)

/**
 * 列表用会话：空「新会话」不进历史 · 且严格按当前岗位包隔离
 */
const visibleThreads = computed(() =>
  threads.value
    .filter((t) => t.jobPack === jobPack.value && !isFreshThread(t))
    .sort((a, b) => b.updatedAt - a.updatedAt),
)

const sopChips = computed(() => SOP_BY_JOB[jobPack.value])

const isEnterprise = computed(() => accountKind.value === 'enterprise')

/** 工作记录：仅企业用户可见 */
const canSeeObserve = computed(() => isEnterprise.value)

/** 当前角色允许的观测视野 Tab */
const allowedScopes = computed((): ObserveScope[] => {
  if (!canSeeObserve.value) return []
  if (orgRole.value === 'executive' || orgRole.value === 'super_admin') {
    return ['self', 'company']
  }
  if (orgRole.value === 'dept_lead') return ['self', 'dept']
  return ['self']
})

/** 企业管理：企业身份下的超级管理员组织角色 */
const canOpenAdmin = computed(
  () => isEnterprise.value && orgRole.value === 'super_admin',
)

/** 公司级观测（高管 / 超级管理员） */
const isCompanyObserver = computed(
  () => orgRole.value === 'executive' || orgRole.value === 'super_admin',
)

const accountLabel = computed(() =>
  accountKind.value === 'enterprise' ? '企业用户' : '普通用户',
)

const orgRoleLabel = computed(() => {
  if (orgRole.value === 'super_admin') return '超级管理员'
  if (orgRole.value === 'executive') return '高管'
  if (orgRole.value === 'dept_lead') return '部门负责人'
  return '普通员工'
})

const jobLabel = computed(() => {
  const map: Record<JobPack, string> = {
    general: '通用办公',
    admin_oa: '行政 OA',
    finance: '财务',
    workshop: '车间 MES',
    warehouse: '仓管 WMS',
  }
  return map[jobPack.value]
})

const meName = computed(() =>
  accountKind.value === 'personal' ? '普通用户演示' : personForJob(jobPack.value),
)

const myDept = computed(() =>
  accountKind.value === 'personal' ? '综合办公' : deptForJob(jobPack.value),
)

/** 公司全量下的部门清单（仅当前岗位包域内） */
const companyDepts = computed(() => {
  const set = new Set(domainTasks.value.map((t) => t.dept))
  return [...set].sort()
})

/** 当前可下钻的部门列表：高管=全公司；部门负责人=本部门 */
const drillDeptOptions = computed(() => {
  if (isCompanyObserver.value && observeScope.value === 'company') {
    return companyDepts.value
  }
  if (orgRole.value === 'dept_lead' && observeScope.value === 'dept') {
    return [myDept.value]
  }
  return [] as string[]
})

/** 当前下钻部门内的人员（公司观察者选部门后 / 部门负责人看本部门） */
const companyPeople = computed(() => {
  const dept =
    drillDept.value ||
    (orgRole.value === 'dept_lead' && observeScope.value === 'dept' ? myDept.value : null)
  if (!dept) return [] as string[]
  const set = new Set(domainTasks.value.filter((t) => t.dept === dept).map((t) => t.initiator))
  return [...set].sort()
})

const canDrillDown = computed(
  () =>
    (isCompanyObserver.value && observeScope.value === 'company') ||
    (orgRole.value === 'dept_lead' && observeScope.value === 'dept'),
)

const drillPathLabel = computed(() => {
  if (isCompanyObserver.value && observeScope.value === 'company') {
    const parts = ['公司']
    if (drillDept.value) parts.push(drillDept.value)
    if (drillPerson.value) parts.push(drillPerson.value)
    return parts.join(' › ')
  }
  if (orgRole.value === 'dept_lead' && observeScope.value === 'dept') {
    const parts = ['本部门', myDept.value]
    if (drillPerson.value) parts.push(drillPerson.value)
    return parts.join(' › ')
  }
  return ''
})

/**
 * 岗位包域池：仓储 / 车间 / 财务 / 行政 / 通用 绝对隔离
 * 即使高管「公司」视野，也只看当前岗位包对应系统，不串单
 */
const domainTasks = computed(() =>
  tasks.value.filter((t) => t.assigneeRole === jobPack.value),
)

/** 与我相关：仅当前岗位包内 */
function filterSelfTasks(list: TaskInstance[]) {
  const me = meName.value
  const role = jobPack.value
  return list
    .filter((t) => t.assigneeRole === role)
    .filter(
      (t) =>
        t.initiator === me ||
        t.approval?.who === me ||
        t.status === 'waiting_user',
    )
    .sort((a, b) => b.updatedAt - a.updatedAt)
}

const scopedTasks = computed(() => {
  const list = domainTasks.value
  const scope = observeScope.value

  if (scope === 'company' && canSeeObserve.value && isCompanyObserver.value) {
    let rows = [...list]
    if (drillDept.value) rows = rows.filter((t) => t.dept === drillDept.value)
    if (drillPerson.value) rows = rows.filter((t) => t.initiator === drillPerson.value)
    return rows.sort((a, b) => b.updatedAt - a.updatedAt)
  }

  if (scope === 'dept' && allowedScopes.value.includes('dept')) {
    let rows = list.filter((t) => t.dept === myDept.value)
    if (drillPerson.value) rows = rows.filter((t) => t.initiator === drillPerson.value)
    return rows.sort((a, b) => b.updatedAt - a.updatedAt)
  }

  return filterSelfTasks(list)
})

/** 组织视野 × 日期范围（观测页主列表） */
const visibleTasks = computed(() => {
  const bounds = dateBounds()
  return scopedTasks.value.filter((t) => inDateRange(t, bounds))
})

/** 再叠状态筛选 · PC / 手机列表同源 */
const filteredVisibleTasks = computed(() => {
  let list =
    statusFilter.value === 'all'
      ? visibleTasks.value
      : visibleTasks.value.filter((t) => t.status === statusFilter.value)
  const q = taskSearchQuery.value.trim().toLowerCase()
  if (!q) return list
  return list.filter((t) => {
    const hay = [
      t.title,
      t.intent,
      t.evidence,
      t.initiator,
      t.dept,
      t.approval?.who,
      ...(t.resultRefs ?? []),
    ]
      .filter(Boolean)
      .join(' ')
      .toLowerCase()
    return hay.includes(q)
  })
})

const blockedCount = computed(
  () =>
    scopedTasks.value.filter(
      (t) => t.status === 'waiting_approval' || t.status === 'waiting_user',
    ).length,
)

/** 会话顶条：始终「今日」，不跟观测页日期筛选走 */
const todaySummaryTasks = computed(() => {
  const bounds = { from: startOfDay(Date.now()), to: endOfDay(Date.now()) }
  return scopedTasks.value
    .filter((t) => t.status !== 'cancelled' && inDateRange(t, bounds))
    .slice(0, 4)
})

/**
 * 加号可选工作记录：与我有关 · 未完成优先（完成/取消靠后）
 */
const pickableWorkRecords = computed(() => {
  const list = filterSelfTasks(domainTasks.value)
  const rank = (t: TaskInstance) => {
    if (t.status === 'waiting_user') return 0
    if (t.status === 'waiting_approval') return 1
    if (t.status === 'failed') return 2
    if (t.status === 'running') return 3
    if (t.status === 'done') return 8
    return 9
  }
  return [...list].sort((a, b) => {
    const d = rank(a) - rank(b)
    if (d !== 0) return d
    return b.updatedAt - a.updatedAt
  })
})

function buildTaskStory(t: TaskInstance) {
  if (t.storyBrief) {
    return {
      origin: t.storyBrief.origin,
      process: t.storyBrief.process,
      parties: t.storyBrief.parties,
      timestamps: t.storyBrief.timestamps,
      outcome: t.storyBrief.outcome ?? `当前状态：${TASK_STATUS_LABEL[t.status]}`,
    }
  }
  return {
    origin: t.intent,
    process: [t.evidence, t.approval ? `审批节点：${t.approval.who}（${t.approval.rule}）` : ''].filter(
      Boolean,
    ),
    parties: [t.initiator, t.approval?.who].filter(Boolean) as string[],
    timestamps: [`最近更新 ${new Date(t.updatedAt).toLocaleString('zh-CN', { hour12: false })}`],
    outcome: `当前状态：${TASK_STATUS_LABEL[t.status]}`,
  }
}

/** 沟通加号：把工作记录发到当前 IM 会话 */
function sendWorkRecordFromAttach(taskId: string) {
  const t = tasks.value.find((x) => x.id === taskId)
  if (!t) return
  const story = buildTaskStory(t)
  imStore.sendWorkRecordCard({
    matterId: t.id,
    matterTitle: t.title,
    matterStatus: TASK_STATUS_LABEL[t.status],
    text: [
      `意图：${t.intent}`,
      `证据：${t.evidence}`,
      `当事人：${story.parties.join('、')}`,
      story.outcome,
    ].join('\n'),
  })
}

/**
 * 助理加号：拉起事项来龙去脉（不自动建群）
 * 若协同群仍在且事未结 → 建议回群；否则可建议发起协同（用户点确认才建）
 */
function bringWorkRecordToAssistant(taskId: string) {
  const t = tasks.value.find((x) => x.id === taskId)
  const thread = activeThread.value
  if (!t || !thread) return

  const story = buildTaskStory(t)
  const existing = imStore.findExistingByMatter(t.id)
  const groupAlive =
    !!existing &&
    !existing.dissolved &&
    existing.lifecycle !== 'closed'

  thread.messages.push({
    id: uid('m'),
    role: 'user',
    text: `请帮我拉起工作记录「${t.title}」，把这件事的来龙去脉讲清楚。`,
    at: Date.now(),
    modality: 'text',
  })

  const body = [
    `已从工作记录拉起事项「${t.title}」。`,
    ``,
    `【起因】${story.origin}`,
    `【过程】`,
    ...story.process.map((p, i) => `${i + 1}. ${p}`),
    `【当事人】${story.parties.join('、')}`,
    `【时间点】${story.timestamps.join(' · ')}`,
    `【结果/现状】${story.outcome}`,
    ``,
    `当前状态：${TASK_STATUS_LABEL[t.status]}${
      t.approval ? ` · 待 ${t.approval.who}` : ''
    }`,
    ``,
    `你可以告诉我：对这件事有没有异议、卡在哪、缺什么。`,
    `我会根据你的反馈判断：是继续在助理侧澄清，还是建议回原协同群 / 发起事项协同（不会自动建群）。`,
  ].join('\n')

  let collabSuggest: CollabSuggest | undefined
  if (groupAlive && existing) {
    collabSuggest = {
      matterId: t.id,
      matterTitle: t.title,
      diagnosis: `事项仍在协同群「${existing.title}」推进中（未解散）。若你对过程或现状有异议，可直接回群与相关人对齐。`,
      question: '是否回到该协同群继续讨论 / 催办？',
      stakeholderIds: existing.memberIds.filter((id) => id !== 'buddy-ai'),
      preferredKind: 'group',
      assistantThreadId: activeThreadId.value,
      actionMode: 'return',
      returnConvId: existing.id,
      groupTitle: existing.title,
      ctaLabel: '回到协同群',
    }
  } else if (taskNeedsOthersCollab(t) || t.status === 'running') {
    const stakeholders: string[] = []
    if (t.approval?.who.includes('陈')) stakeholders.push('c-chen')
    else if (t.assigneeRole === 'warehouse') stakeholders.push('c-chen', 'c-zhao')
    else if (t.assigneeRole === 'workshop') stakeholders.push('c-wang')
    else stakeholders.push('c-chen')
    collabSuggest = {
      matterId: t.id,
      matterTitle: t.title,
      diagnosis: `若你认为需要相关人一起推动，可发起事项协同（由你确认后才会建群，不会自动建群）。`,
      question: t.approval
        ? `@${t.approval.who} 是否可推进？缺什么材料？`
        : '请相关人确认阻塞点与下一步。',
      stakeholderIds: stakeholders,
      preferredKind: stakeholders.length > 1 ? 'group' : 'dm',
      assistantThreadId: activeThreadId.value,
      actionMode: 'create',
      ctaLabel: '建议发起事项协同',
    }
  }

  pushAssistant(thread, body, collabSuggest)
  thread.updatedAt = Date.now()
  setSideNav('assistant')
}

/** 协同建议卡 CTA：回群 或 发起协同（均需用户点击） */
function actOnCollabSuggest(suggest: CollabSuggest) {
  const live = imStore.resolveCollabSuggest(suggest)
  if (live.actionMode === 'return' && live.returnConvId) {
    imStore.selectConv(live.returnConvId)
    setSideNav('im')
    return
  }
  startCollabFromSuggest(live)
}

const dateRangeLabel = computed(() => {
  if (dateRange.value === 'custom' && customFrom.value && customTo.value) {
    return `${customFrom.value} ~ ${customTo.value}`
  }
  return DATE_RANGE_LABEL[dateRange.value]
})

function pushAssistant(thread: Thread, text: string, collabSuggest?: CollabSuggest) {
  const msg: ChatMessage = {
    id: uid('m'),
    role: 'assistant',
    text,
    at: Date.now(),
    collabSuggest,
  }
  thread.messages.push(msg)
  thread.updatedAt = msg.at
}

function formatTaskLine(t: TaskInstance) {
  const st = TASK_STATUS_LABEL[t.status]
  const refs = t.resultRefs?.length ? ` · 单号 ${t.resultRefs.join(' / ')}` : ''
  const ap = t.approval ? ` · 待 ${t.approval.who}` : ''
  return `· ${t.title} 〔${st}${ap}${refs}〕`
}

/** 意图命中工作记录查询（Mock 工具语义） */
function tryAnswerObserveIntent(text: string): string | null {
  const q = text.toLowerCase()
  const hitApproval =
    /审批|卡着|卡住|待批|谁批/.test(text) || q.includes('approval')
  const hitHistory =
    /上周|近.?周|近.?7|近一个月|近.?30|历史|以前办|上个月|按日期/.test(text)
  const hitDone = /办完|完成|今天.*入库|今天.*出库|今天.*付款|做完/.test(text)
  const hitMine = /我的任务|工作记录|进度|观测|任务列表|今天.*事/.test(text)
  const hitStatus = /状态|进度怎样|到哪一步/.test(text)

  if (!hitApproval && !hitDone && !hitMine && !hitStatus && !hitHistory) return null

  if (!canSeeObserve.value) {
    const mine = filterSelfTasks(domainTasks.value)
    if (hitApproval) {
      const rows = mine.filter((t) => t.status === 'waiting_approval')
      if (!rows.length) return '你当前没有卡住的审批。继续说你要办的事即可。'
      return `与你相关的审批中任务：\n` + rows.map(formatTaskLine).join('\n')
    }
    const rows = mine.slice(0, 6)
    return (
      `与你相关的任务摘要：\n` +
      (rows.length ? rows.map(formatTaskLine).join('\n') : '暂无任务。') +
      `\n\n普通用户不开放企业「工作记录」；直接在会话里让我帮你即可。`
    )
  }

  if (hitHistory) {
    if (/近.?30|一个月|上个月/.test(text)) setDateRange('30d')
    else if (/全部|所有历史/.test(text)) setDateRange('all')
    else setDateRange('7d')
    openObserve()
    const pool = visibleTasks.value
    const rows = pool.slice(0, 8)
    return (
      `已切到工作记录 · ${dateRangeLabel.value} · ${scopeLabel(observeScope.value)}：\n` +
      (rows.length
        ? rows.map(formatTaskLine).join('\n')
        : '该日期范围内暂无任务。') +
      `\n\n共 ${pool.length} 条。可在工作记录页改日期或视野。`
    )
  }

  const pool = hitDone
    ? scopedTasks.value.filter((t) => {
        const today = { from: startOfDay(Date.now()), to: endOfDay(Date.now()) }
        return t.status === 'done' && inDateRange(t, today)
      })
    : hitApproval
      ? scopedTasks.value.filter((t) => t.status === 'waiting_approval')
      : visibleTasks.value

  if (hitApproval) {
    const rows = pool
    if (!rows.length) return '当前视野下没有卡住的审批。'
    return (
      `从工作记录拉到 ${rows.length} 条审批中任务（视野：${scopeLabel(observeScope.value)}）：\n` +
      rows.map(formatTaskLine).join('\n') +
      '\n\n可点侧栏「工作记录」看详情。'
    )
  }
  if (hitDone) {
    const rows = pool.slice(0, 6)
    if (!rows.length) {
      return '今日视野下暂无已完成任务。可说「上周办完的」或打开工作记录切日期。'
    }
    return (
      `今日已完成任务（含账本单号引用）：\n` +
      rows.map(formatTaskLine).join('\n') +
      '\n\n列表以任务为主；单号只是账本引用。'
    )
  }
  const rows = pool.slice(0, 8)
  return (
    `工作记录 · ${scopeLabel(observeScope.value)} · ${dateRangeLabel.value} · 共 ${pool.length} 条，摘 ${rows.length} 条：\n` +
    rows.map(formatTaskLine).join('\n') +
    `\n\n待处理 ${blockedCount.value} 条。`
  )
}

function scopeLabel(scope: ObserveScope) {
  if (scope === 'company') return '公司'
  if (scope === 'dept') return '本部门'
  return '与我相关'
}

/** 多模态 Mock：按岗位的语音样本（点按录音后随机一条） */
const VOICE_SAMPLES: Record<JobPack, { text: string; sec: number }[]> = {
  warehouse: [
    { text: '帮我办一笔入库，螺丝 M6，数量两百', sec: 3.8 },
    { text: '这批货到了，按采购单入库', sec: 2.6 },
    { text: '查一下今天入库办完了没有', sec: 2.4 },
  ],
  workshop: [
    { text: '二号线报工，完成五十件', sec: 2.8 },
    { text: '现场有异常，先记一笔等处理', sec: 3.1 },
    { text: '今天我卡着的审批有哪些', sec: 2.5 },
  ],
  finance: [
    { text: '这张发票帮我对一下账', sec: 2.2 },
    { text: '付款申请提交给财务审批', sec: 2.7 },
    { text: '上周办完的付款有哪些', sec: 2.4 },
  ],
  admin_oa: [
    { text: '帮我提一个请假申请，明天下午', sec: 3.0 },
    { text: '会议室预约，周三上午十点', sec: 2.9 },
    { text: '看看我待办的审批', sec: 2.1 },
  ],
  general: [
    { text: '帮我跟进一下那个任务进度', sec: 2.5 },
    { text: '今天还有什么要办的', sec: 2.0 },
    { text: '用语音记一下：下午三点回访客户', sec: 3.4 },
  ],
}

/** 多模态 Mock：拍照/相册场景（Agent 视觉解析） */
const IMAGE_SCENES: Record<
  ImageSceneId,
  { label: string; caption: string; reply: string; titleHint: string }
> = {
  receipt: {
    label: '单据/发票',
    caption: '识别到采购单号 PO-2026-0922-A17 · 金额 ¥12,480 · 供应商 华通五金',
    titleHint: '单据拍照',
    reply:
      '已从照片解析单据：\n· 单号 PO-2026-0922-A17\n· 金额 ¥12,480\n· 供应商 华通五金\n\n建议下一步：按此单办入库 / 对账。确认后我按岗位策略引导（Mock，不写真实系统）。',
  },
  board: {
    label: '产线看板',
    caption: '识别到产线看板：二号线 · 计划 200 · 完成 148 · 异常 2',
    titleHint: '看板拍照',
    reply:
      '已解析现场看板：\n· 二号线完成 148/200\n· 异常 2 条待处理\n\n可以说「按看板报工」或「登记异常」，我来引导办理。',
  },
  goods: {
    label: '实物/货箱',
    caption: '识别到货箱标签：SKU M6-螺钉 · 箱数 4 · 批次 B2409',
    titleHint: '实物拍照',
    reply:
      '已识别货箱标签：\n· SKU M6-螺钉\n· 4 箱 · 批次 B2409\n\n可确认后发起入库或盘点（Mock）。',
  },
  idcard: {
    label: '工牌/人员',
    caption: '识别到工牌：张工 · 车间二组 · 工号 W-208',
    titleHint: '工牌拍照',
    reply:
      '已识别工牌信息：张工（W-208）· 车间二组。\n可用于报工归属或权限核对。要继续办哪一步？',
  },
  whiteboard: {
    label: '白板备忘',
    caption: '识别到手写备忘：周五盘点 · 缺料跟进 · 回访客户',
    titleHint: '白板拍照',
    reply:
      '已从白板抽出待办：\n1. 周五盘点\n2. 缺料跟进\n3. 回访客户\n\n要我按第一条开任务引导吗？',
  },
}

function strategyHintForJob(): string {
  return jobPack.value === 'warehouse'
    ? '已匹配 WMS 入库/出库策略'
    : jobPack.value === 'workshop'
      ? '已匹配 MES 报工/异常策略'
      : jobPack.value === 'finance'
        ? '已匹配财务对账策略'
        : jobPack.value === 'admin_oa'
          ? '已匹配 OA 审批策略'
          : '已匹配通用办公策略'
}

function replyToUserText(thread: Thread, text: string) {
  const observeReply = tryAnswerObserveIntent(text)
  if (observeReply) {
    pushAssistant(thread, observeReply)
    return
  }

  const openTask = tasks.value.find(
    (t) => text.includes(t.title.slice(0, 8)) || text.includes(t.id),
  )
  if (openTask && /打开|查看|详情|进度/.test(text)) {
    if (!canSeeObserve.value) {
      pushAssistant(
        thread,
        `任务「${openTask.title}」状态：${TASK_STATUS_LABEL[openTask.status]}` +
          (openTask.resultRefs?.length
            ? `\n账本引用：${openTask.resultRefs.join(' · ')}`
            : '') +
          `\n\n普通用户无企业工作记录页；需要继续办理直接说下一步。`,
      )
      return
    }
    selectedTaskId.value = openTask.id
    openObserve()
    pushAssistant(
      thread,
      `已打开任务「${openTask.title}」到工作记录。\n状态：${TASK_STATUS_LABEL[openTask.status]}` +
        (openTask.resultRefs?.length
          ? `\n账本引用：${openTask.resultRefs.join(' · ')}`
          : ''),
    )
    return
  }

  const observeHint = canSeeObserve.value
    ? '查进度可说「我卡着的审批」，或打开侧栏「工作记录」。'
    : '查进度直接问我即可。'

  pushAssistant(
    thread,
    `${strategyHintForJob()}。\n下一步：请确认关键信息，我会逐步引导完成（Mock，不写真实系统）。\n${observeHint}\n\n也可以语音说、或拍照让我读单据/现场。`,
  )
}

function sendText(raw: string) {
  const text = raw.trim()
  if (!text) return
  const thread = activeThread.value
  thread.messages.push({
    id: uid('m'),
    role: 'user',
    text,
    at: Date.now(),
    modality: 'text',
  })
  if (thread.title === '新会话') {
    thread.title = text.slice(0, 18) + (text.length > 18 ? '…' : '')
  }
  thread.updatedAt = Date.now()
  draft.value = ''
  replyToUserText(thread, text)
}

/** 模拟语音：点按「说完」后写入转写，再走同一意图引擎 */
function sendVoice(opts?: { transcript?: string; voiceSec?: number }) {
  const samples = VOICE_SAMPLES[jobPack.value]
  const pick = samples[Math.floor(Math.random() * samples.length)]!
  const transcript = (opts?.transcript ?? pick.text).trim()
  if (!transcript) return
  const voiceSec = opts?.voiceSec ?? pick.sec
  const thread = activeThread.value
  thread.messages.push({
    id: uid('m'),
    role: 'user',
    text: transcript,
    at: Date.now(),
    modality: 'voice',
    voiceSec,
  })
  if (thread.title === '新会话') {
    thread.title = `语音 · ${transcript.slice(0, 14)}${transcript.length > 14 ? '…' : ''}`
  }
  thread.updatedAt = Date.now()
  pushAssistant(
    thread,
    `已听懂（语音 ${voiceSec.toFixed(1)}s）：「${transcript}」\n正在按意图办理…`,
  )
  window.setTimeout(() => replyToUserText(thread, transcript), 280)
}

/** 模拟拍照/相册：解析场景后给出可执行下一步 */
function sendImage(opts: {
  source: 'camera' | 'album'
  scene?: ImageSceneId
}) {
  const keys = Object.keys(IMAGE_SCENES) as ImageSceneId[]
  const scene = opts.scene ?? keys[Math.floor(Math.random() * keys.length)]!
  const meta = IMAGE_SCENES[scene]
  const thread = activeThread.value
  thread.messages.push({
    id: uid('m'),
    role: 'user',
    text: meta.caption,
    at: Date.now(),
    modality: 'image',
    imageUrl: mockImageDataUrl(scene),
    imageSource: opts.source,
  })
  if (thread.title === '新会话') {
    thread.title = `${opts.source === 'camera' ? '拍照' : '相册'} · ${meta.titleHint}`
  }
  thread.updatedAt = Date.now()
  let collabSuggest: CollabSuggest | undefined
  let reply = `${opts.source === 'camera' ? '已收到现场照片' : '已收到相册图片'}，正在解析…\n\n${meta.reply}\n\n${strategyHintForJob()}。`
  if (scene === 'board' && jobPack.value === 'workshop') {
    const existing = imStore.findExistingByMatter('tk-ws-02')
    reply =
      '已解析现场看板：\n· 二号线完成 148/200 · 异常 2\n· 对应事项「二号线异常 · AI推动」缺料停线\n\nAI 无法代确认 SKU/数量与能否调拨，建议进异常协同：先认领异常卡，再现场确认。'
    collabSuggest = existing
      ? {
          matterId: 'tk-ws-02',
          matterTitle: '二号线异常 · AI推动',
          diagnosis: '看板入诊成立 · 缺料停线 · 通道已在。',
          question: '是否回到异常协同继续认领 / 现场确认？',
          stakeholderIds: ['c-wang', 'c-zhang'],
          preferredKind: 'group',
          scene: 'andon',
          actionMode: 'return',
          returnConvId: existing.id,
          groupTitle: existing.title,
          ctaLabel: '回到异常协同',
        }
      : {
          matterId: 'tk-ws-02',
          matterTitle: '二号线异常 · AI推动',
          diagnosis: '看板入诊：线体 3 缺料停线。AI 不能代确认规格与调拨。',
          question: '@王班长 缺料 SKU 与数量？@张仓管 线边是否可调拨？',
          stakeholderIds: ['c-wang', 'c-zhang'],
          preferredKind: 'group',
          scene: 'andon',
          actionMode: 'create',
          groupTitle: '二号线异常 · AI推动',
          ctaLabel: '接受建议并建群',
        }
  }
  pushAssistant(thread, reply, collabSuggest)
}

function listImageScenes() {
  return (Object.keys(IMAGE_SCENES) as ImageSceneId[]).map((id) => ({
    id,
    label: IMAGE_SCENES[id].label,
  }))
}

function injectSop(chip: SopChip) {
  draft.value = chip.intent
  sendText(chip.intent)
}

function flashNewThreadHint(text = '当前已是新对话') {
  newThreadHint.value = text
  if (newThreadHintTimer != null) window.clearTimeout(newThreadHintTimer)
  newThreadHintTimer = window.setTimeout(() => {
    newThreadHint.value = ''
    newThreadHintTimer = null
  }, 1600)
}

/** 空新对话：标题为新会话，且尚无用户实质输入 */
function isFreshThread(thread: Thread = activeThread.value) {
  if (thread.title !== '新会话') return false
  return !thread.messages.some((m) => m.role === 'user')
}

/** 丢掉闲置空会话（切换走 / 再建前），避免列表里堆「新会话」 */
function purgeOrphanFreshThreads(keepId?: string) {
  const next = threads.value.filter((t) => {
    if (keepId && t.id === keepId) return true
    return !isFreshThread(t)
  })
  if (next.length !== threads.value.length) {
    threads.value = next
  }
}

/** 完全无数据时才挂一条默认新会话，供直接开干 */
function ensureBootstrapThread() {
  if (threads.value.length > 0) return
  const t = seedThread(canSeeObserve.value)
  t.id = uid('th')
  threads.value = [t]
  activeThreadId.value = t.id
}

ensureBootstrapThread()

function selectThread(id: string) {
  const hit = threads.value.find((t) => t.id === id)
  if (!hit || hit.jobPack !== jobPack.value) return
  const leaving = activeThreadId.value
  activeThreadId.value = id
  if (leaving !== id) purgeOrphanFreshThreads(id)
  imStore.closeAttachPanel()
  setSideNav('assistant')
  mobileDrawerOpen.value = false
}

function openMobileDrawer() {
  mobileDrawerOpen.value = true
}

function closeMobileDrawer() {
  mobileDrawerOpen.value = false
}

/**
 * 新建任务：已是空新对话 → 只提示；
 * 否则清掉闲置空会话再开一条，直接进入工作（不进历史列表直到有用户输入）
 */
function newThread(): boolean {
  if (isFreshThread()) {
    flashNewThreadHint('当前已是新对话')
    setSideNav('assistant')
    mobileDrawerOpen.value = false
    return false
  }
  purgeOrphanFreshThreads()
  const t = seedThread(canSeeObserve.value, jobPack.value)
  t.id = uid('th')
  t.jobPack = jobPack.value
  t.messages = [
    {
      id: uid('m'),
      role: 'assistant',
      text: canSeeObserve.value
        ? `新会话已打开（${jobLabel.value}）。可打字、语音或拍照。SOP 快捷仍可用；也可问工作进度。`
        : '新会话已打开。可打字、语音或拍照。点下方快捷入口，我来辅助你完成。',
      at: Date.now(),
    },
  ]
  threads.value.unshift(t)
  activeThreadId.value = t.id
  setSideNav('assistant')
  mobileDrawerOpen.value = false
  return true
}

function clampObserveScope() {
  const allowed = allowedScopes.value
  if (!allowed.includes(observeScope.value)) {
    observeScope.value = allowed[0] ?? 'self'
  }
  drillPerson.value = null
  if (observeScope.value === 'dept' && orgRole.value === 'dept_lead') {
    drillDept.value = myDept.value
  } else if (observeScope.value !== 'company') {
    drillDept.value = null
  }
}

function setAccount(kind: AccountKind) {
  accountKind.value = kind
  if (kind === 'personal') {
    adminOpen.value = false
    observeScope.value = 'self'
    drillDept.value = null
    drillPerson.value = null
    setJob('general')
    if (mainPane.value === 'observe' || mobileTab.value === 'observe') {
      setSideNav('assistant')
    }
  } else {
    clampObserveScope()
  }
}

function setOrgRole(role: OrgRole) {
  orgRole.value = role
  clampObserveScope()
  if (role !== 'super_admin') {
    adminOpen.value = false
  }
}

function setJob(pack: JobPack) {
  if (jobPack.value === pack) return
  jobPack.value = pack
  clampObserveScope()
  drillDept.value = null
  drillPerson.value = null
  const meByJob: Record<JobPack, string> = {
    warehouse: 'c-zhang',
    workshop: 'c-wang',
    finance: 'c-li',
    admin_oa: 'c-sun',
    general: 'c-zhang',
  }
  imStore.meId.value = meByJob[pack]
  // 切换系统宇宙：会话切到该岗位包默认/首条实质会话
  const prefer = DEFAULT_THREAD_BY_JOB[pack]
  const hit = threads.value.find((t) => t.id === prefer && t.jobPack === pack)
  if (hit) {
    activeThreadId.value = hit.id
  } else {
    const list = threads.value
      .filter((t) => t.jobPack === pack && !isFreshThread(t))
      .sort((a, b) => b.updatedAt - a.updatedAt)
    if (list[0]) {
      activeThreadId.value = list[0].id
    } else {
      const t = seedThread(canSeeObserve.value, pack)
      t.id = uid('th')
      threads.value.unshift(t)
      activeThreadId.value = t.id
    }
  }
  mobileDrawerOpen.value = false
}

function setSideNav(key: SideNavKey) {
  if (key === 'observe' && !canSeeObserve.value) {
    key = 'assistant'
  }
  imStore.closeAttachPanel()
  sideNavKey.value = key
  if (key === 'assistant') {
    mainPane.value = 'chat'
    mobileTab.value = 'chat'
    selectedTaskId.value = null
    return
  }
  if (key === 'im') {
    mainPane.value = 'im'
    mobileTab.value = 'im'
    selectedTaskId.value = null
    return
  }
  if (key === 'observe') {
    clampObserveScope()
    mainPane.value = 'observe'
    mobileTab.value = 'observe'
    return
  }
  if (key === 'project') {
    assetTab.value = 'project'
    mainPane.value = 'placeholder'
    selectedTaskId.value = null
    mobileTab.value = 'project'
    return
  }
  if (key === 'library') {
    assetTab.value = 'knowledge'
    mainPane.value = 'placeholder'
    selectedTaskId.value = null
    mobileTab.value = 'library'
    return
  }
  if (key === 'experts') {
    assetTab.value = 'skill'
    mainPane.value = 'placeholder'
    selectedTaskId.value = null
    mobileTab.value = 'experts'
    return
  }
  mainPane.value = 'placeholder'
  selectedTaskId.value = null
  if (mobileTab.value === 'observe' && !canSeeObserve.value) {
    mobileTab.value = 'chat'
  }
}

function setMainPane(pane: MainPane) {
  if (pane === 'observe') {
    openObserve()
    return
  }
  if (pane === 'im') {
    setSideNav('im')
    return
  }
  if (pane === 'placeholder') {
    mainPane.value = 'placeholder'
    return
  }
  setSideNav('assistant')
}

function openObserve() {
  if (!canSeeObserve.value) {
    setSideNav('assistant')
    return
  }
  clampObserveScope()
  sideNavKey.value = 'observe'
  mainPane.value = 'observe'
  mobileTab.value = 'observe'
}

/** 手机底栏切换：回写 PC 主面板（数据同源） */
function setMobileTab(tab: MobileTab) {
  if (tab === 'observe' && !canSeeObserve.value) {
    tab = 'chat'
  }
  mobileDrawerOpen.value = false
  imStore.closeAttachPanel()
  if (tab === 'chat') {
    mobileTab.value = 'chat'
    sideNavKey.value = 'assistant'
    mainPane.value = 'chat'
    selectedTaskId.value = null
    return
  }
  if (tab === 'im') {
    mobileTab.value = 'im'
    sideNavKey.value = 'im'
    mainPane.value = 'im'
    selectedTaskId.value = null
    return
  }
  if (tab === 'observe') {
    mobileTab.value = 'observe'
    clampObserveScope()
    sideNavKey.value = 'observe'
    mainPane.value = 'observe'
    return
  }
  if (tab === 'project') {
    setSideNav('project')
    return
  }
  if (tab === 'library') {
    setSideNav('library')
    return
  }
  if (tab === 'experts') {
    setSideNav('experts')
    return
  }
  // mine：仅手机页
  mobileTab.value = 'mine'
}

function setObserveScope(scope: ObserveScope) {
  if (!allowedScopes.value.includes(scope)) return
  observeScope.value = scope
  drillPerson.value = null
  if (scope === 'dept' && orgRole.value === 'dept_lead') {
    drillDept.value = myDept.value
  } else {
    drillDept.value = null
  }
}

function drillToDept(dept: string) {
  if (isCompanyObserver.value && observeScope.value === 'company') {
    drillDept.value = dept
    drillPerson.value = null
    return
  }
  if (orgRole.value === 'dept_lead' && observeScope.value === 'dept') {
    if (dept !== myDept.value) return
    drillDept.value = dept
    drillPerson.value = null
  }
}

function drillToPerson(person: string) {
  if (isCompanyObserver.value && observeScope.value === 'company') {
    if (!drillDept.value) return
    drillPerson.value = person
    return
  }
  if (orgRole.value === 'dept_lead' && observeScope.value === 'dept') {
    drillDept.value = myDept.value
    drillPerson.value = person
  }
}

function drillUp() {
  if (drillPerson.value) {
    drillPerson.value = null
    return
  }
  if (isCompanyObserver.value && drillDept.value) {
    drillDept.value = null
  }
}

function setDateRange(preset: DateRangePreset) {
  dateRange.value = preset
  if (preset !== 'custom') {
    customFrom.value = ''
    customTo.value = ''
  }
}

function setCustomDateRange(from: string, to: string) {
  customFrom.value = from
  customTo.value = to
  dateRange.value = 'custom'
}

function setStatusFilter(st: TaskStatus | 'all') {
  statusFilter.value = st
}

/** 从会话顶条进入：打开观测并切到历史（近 7 天） */
function openObserveHistory() {
  if (!canSeeObserve.value) return
  setDateRange('7d')
  openObserve()
}

function openTask(id: string) {
  selectedTaskId.value = id
  if (canSeeObserve.value) openObserve()
}

/** AI 诊断卡 → 发起 IM 协同 */
function startCollabFromSuggest(suggest: CollabSuggest) {
  const thread = activeThread.value
  const hit = thread.messages.find((m) => m.collabSuggest?.matterId === suggest.matterId)
  imStore.startFromSuggest(
    {
      ...suggest,
      assistantThreadId: suggest.assistantThreadId ?? activeThreadId.value,
      originAssistantMsgId: suggest.originAssistantMsgId ?? hit?.id,
      originCaptureMsgId: suggest.originCaptureMsgId,
      originLocator:
        suggest.originLocator ??
        `助理「${thread.title}」诊断 #${hit?.id ?? '—'} · 工作记录 ${suggest.matterId}`,
    },
    jobPack.value,
  )
  setSideNav('im')
}

/** 工作记录卡点 → 按任务锁人发起协同 */
function startCollabForTask(taskId: string) {
  const t = tasks.value.find((x) => x.id === taskId)
  if (!t) return
  const stakeholders: string[] = []
  if (t.id === 'tk-wh-s3-b' || /抽检与过账/.test(t.title)) {
    stakeholders.push('c-zhao')
  } else if (t.id === 'tk-wh-s4-b' || /领料断链追责|领料断链|MES 与 WMS/.test(t.title)) {
    stakeholders.push('c-wang')
  } else if (t.approval?.who.includes('陈')) stakeholders.push('c-chen')
  else if (t.approval?.who.includes('郑') || t.approval?.who.includes('班'))
    stakeholders.push('c-wang')
  else if (t.assigneeRole === 'warehouse') stakeholders.push('c-chen')
  else if (t.assigneeRole === 'workshop') stakeholders.push('c-wang')
  else if (t.assigneeRole === 'finance') stakeholders.push('c-li')
  else if (t.assigneeRole === 'admin_oa') stakeholders.push('c-sun')
  else stakeholders.push('c-chen')

  const cross =
    t.assigneeRole !== jobPack.value &&
    t.assigneeRole !== 'general' &&
    jobPack.value !== 'general'

  const andonTitle =
    t.id === 'tk-ws-02' ||
    t.id === 'tk-ws-07' ||
    t.id === 'tk-ws-08' ||
    t.id === 'tk-ws-09' ||
    t.id === 'tk-ws-10' ||
    /产线异常|号线异常|Andon|停线/.test(t.title)
  const challengeTitle =
    t.id === 'tk-wh-s3-b' || /抽检与过账|完成率缺口|完成率对质/.test(t.title)
  const traceTitle =
    t.id === 'tk-wh-s4-b' || /领料断链追责|领料断链|直查直追|MES 与 WMS/.test(t.title)
  const suggest: CollabSuggest = {
    matterId: t.id,
    matterTitle: t.title,
    diagnosis: `事项「${t.title}」状态 ${TASK_STATUS_LABEL[t.status]}。${t.evidence}${
      t.approval ? ` · 当前节点：${t.approval.who}（${t.approval.rule}）` : ''
    }`,
    question: challengeTitle
      ? '@赵质检 抽检批次与不良判定依据？@张仓管 过账与库位是否同一窗口？'
      : traceTitle
        ? '@王班长 领料/扣料凭证与工单节点？@张仓管 出库单与库位账是否同一窗口？'
        : t.approval
          ? `@${t.approval.who} 该节点是否可推进？缺什么材料？`
          : '请相关人确认阻塞点与下一步。',
    stakeholderIds: stakeholders,
    preferredKind: challengeTitle || traceTitle || stakeholders.length > 1 ? 'group' : 'dm',
    crossDomainWarn: cross || challengeTitle || traceTitle,
    scene: andonTitle
      ? 'andon'
      : challengeTitle
        ? 'challenge'
        : traceTitle
          ? 'trace'
          : 'bottleneck',
    actionMode: 'create',
    /** 三名同词：工作记录名即群名，接受前后不跳变 */
    groupTitle: t.title,
    ctaLabel: andonTitle
      ? '接受建议并建群'
      : challengeTitle
        ? '接受建议并对质'
        : traceTitle
          ? '接受建议并追责'
          : undefined,
    sides: traceTitle
      ? [
          { label: '车间主张 · ', claim: 'MES 已扣料 · 工单显示已领料上线' },
          { label: '仓储主张 · ', claim: 'WMS 库位仍有账 · 未见出库过账' },
        ]
      : undefined,
  }
  startCollabFromSuggest(suggest)
}

function openIm() {
  setSideNav('im')
}

/** 按事项标题回到对应协同群（助理同步卡 CTA） */
function openImForMatterTitle(matterTitle: string) {
  const t = tasks.value.find(
    (x) => x.title === matterTitle || x.title.includes(matterTitle) || matterTitle.includes(x.title),
  )
  if (t) {
    const existing = imStore.findExistingByMatter(t.id)
    if (existing) {
      imStore.selectConv(existing.id)
      setSideNav('im')
      return
    }
  }
  const byTitle = imStore.conversations.value.find(
    (c) =>
      !c.dissolved &&
      (c.matterTitle === matterTitle ||
        c.title.includes(matterTitle.slice(0, 8)) ||
        (c.matterTitle && matterTitle.includes(c.matterTitle.slice(0, 6)))),
  )
  if (byTitle) {
    imStore.selectConv(byTitle.id)
    setSideNav('im')
    return
  }
  setSideNav('im')
}

/** IM 关键节点自动摘要 → 写入原助理线程 */
function ingestImAutoSync(p: {
  assistantThreadId: string
  brief: string
  matterTitle: string
  groupTitle?: string
  originLocator?: string
}) {
  const thread = threads.value.find((t) => t.id === p.assistantThreadId)
  if (!thread) return
  const loc = p.originLocator && !p.brief.includes('定位：') ? `定位：${p.originLocator}\n` : ''
  const group = p.groupTitle
  const head = group && !p.brief.includes('协同群：') ? `协同群：${group}\n工作记录：${p.matterTitle}\n` : ''
  const tag = group ? `协同群「${group}」` : `事项「${p.matterTitle}」`
  pushAssistant(
    thread,
    loc + head + p.brief + `\n\n（AI 已感知协同进度 · ${tag}）`,
  )
}

/** 仅回到原助理会话并定位入诊/诊断消息 */
function openAssistantFromIm(threadId: string, originMsgId?: string) {
  const exists = threads.value.find((t) => t.id === threadId)
  if (!exists) return
  activeThreadId.value = threadId
  setSideNav('assistant')
  const hit =
    originMsgId && exists.messages.some((m) => m.id === originMsgId)
      ? originMsgId
      : exists.messages.find((m) => m.collabSuggest)?.id
  focusMessageId.value = hit ?? null
}

/** 带核心信息问助理 */
function openAssistantWithImBrief(p: {
  assistantThreadId: string
  brief: string
  askIntent: string
  matterTitle: string
  groupTitle?: string
  originAssistantMsgId?: string
}) {
  const thread = threads.value.find((t) => t.id === p.assistantThreadId)
  if (!thread) return
  activeThreadId.value = thread.id
  setSideNav('assistant')
  thread.messages.push({
    id: uid('m'),
    role: 'user',
    text: `${p.askIntent}\n\n—— 群协同核心信息 ——\n${p.brief}`,
    at: Date.now(),
    modality: 'text',
  })
  thread.updatedAt = Date.now()
  pushAssistant(
    thread,
    [
      `已解读你从协同群带回的核心信息。`,
      ``,
      `【对齐建群初衷】协同群「${p.groupTitle ?? p.matterTitle}」。`,
      `【定位】已锚定入诊/诊断节点 ${p.originAssistantMsgId ?? '（见上方高亮）'}。`,
      `【起因】见锚定的入诊与诊断。`,
      `【过程】见关键节点与对话摘录。`,
      `【结论/缺口】以最新同步与带回摘要为准。`,
      ``,
      `若仍阻塞，可继续在助理侧下指令，或返回协同群催办相关人。`,
    ].join('\n'),
  )
  const pin =
    p.originAssistantMsgId && thread.messages.some((m) => m.id === p.originAssistantMsgId)
      ? p.originAssistantMsgId
      : thread.messages.find((m) => m.collabSuggest?.matterTitle === p.matterTitle)?.id
  focusMessageId.value = pin ?? null
}

/** IM → 工作记录：读事项快照（回写预览） */
function getMatterSnapshotForIm(matterId: string) {
  const t = tasks.value.find((x) => x.id === matterId)
  if (!t) return null
  return {
    matterId: t.id,
    title: t.title,
    status: t.status,
    statusLabel: TASK_STATUS_LABEL[t.status],
    evidence: t.evidence,
  }
}

/** IM → 工作记录：确认回写（S5 中间态 · 待办结） */
function applyMatterRewriteFromIm(
  matterId: string,
  patch: { status: string; evidence: string; outcome?: string },
) {
  const t = tasks.value.find((x) => x.id === matterId)
  if (!t) return false
  const next = patch.status as TaskStatus
  if (TASK_STATUS_LABEL[next]) t.status = next
  t.evidence = patch.evidence
  t.updatedAt = Date.now()
  if (t.storyBrief) {
    t.storyBrief.outcome =
      patch.outcome ?? `协同已回写 · ${TASK_STATUS_LABEL[t.status]} · 待确认办结`
    t.storyBrief.process = [
      ...(t.storyBrief.process ?? []).slice(-5),
      `IM 回写：${patch.evidence.slice(0, 48)}`,
    ]
  }
  return true
}

/** IM → 工作记录：办结定稿 */
function applyMatterDoneFromIm(matterId: string, evidence: string) {
  const t = tasks.value.find((x) => x.id === matterId)
  if (!t) return false
  t.status = 'done'
  t.evidence = evidence
  t.updatedAt = Date.now()
  if (t.storyBrief) {
    t.storyBrief.outcome = `正常办结 · ${evidence.slice(0, 80)}`
  }
  return true
}

function alignMatterTitleFromIm(matterId: string, title: string) {
  const t = tasks.value.find((x) => x.id === matterId)
  if (!t || !title.trim()) return false
  t.title = title.trim()
  t.updatedAt = Date.now()
  return true
}

registerImAssistantBridge({
    ingestAutoSync: (p) =>
    ingestImAutoSync({
      assistantThreadId: p.assistantThreadId,
      brief: p.brief,
      matterTitle: p.matterTitle,
      groupTitle: p.convTitle,
      originLocator: p.originLocator,
    }),
  openAssistantOnly: openAssistantFromIm,
  openAssistantWithBrief: (p) =>
    openAssistantWithImBrief({
      assistantThreadId: p.assistantThreadId,
      brief: p.brief,
      askIntent: p.askIntent,
      matterTitle: p.matterTitle,
      groupTitle: p.convTitle,
      originAssistantMsgId: p.originAssistantMsgId,
    }),
  getMatterSnapshot: getMatterSnapshotForIm,
  applyMatterRewrite: applyMatterRewriteFromIm,
  applyMatterDone: applyMatterDoneFromIm,
  alignMatterTitle: alignMatterTitleFromIm,
})

function locateTaskNodeMessage(task: TaskInstance): ChatMessage | null {
  const thread = threads.value.find((t) => t.id === task.sessionId)
  if (!thread?.messages.length) return null
  const key = task.title.replace(/\s/g, '').slice(0, 6)
  const ev = task.evidence.replace(/\s/g, '').slice(0, 8)
  const reversed = [...thread.messages].reverse()
  const hit =
    reversed.find(
      (m) =>
        m.role === 'assistant' &&
        (m.text.includes(key) ||
          (ev && m.text.includes(ev)) ||
          m.text.includes('待确认') ||
          m.text.includes('waiting_user') ||
          m.collabSuggest?.matterId === task.id),
    ) ??
    reversed.find((m) => m.role === 'assistant') ??
    reversed[0]
  return hit ?? null
}

/**
 * 工作记录 → 回助理会话并定位待办节点
 * 待我确认/处理：高亮定位到需处理的会话节点；不混入「拉人协同」
 */
function resumeTaskSession(task: TaskInstance) {
  const exists = threads.value.find((t) => t.id === task.sessionId)
  if (exists) {
    activeThreadId.value = exists.id
  } else {
    activeThreadId.value = threads.value[0]!.id
  }
  setSideNav('assistant')

  const node = locateTaskNodeMessage(task)
  const mine = taskNeedsMyAction(task)
  focusMessageId.value = node?.id ?? null

  if (mine) {
    pushAssistant(
      activeThread.value,
      [
        `↑ 已为你定位上方待办节点（${task.title}）`,
        `待办：${task.evidence}`,
        '请在本会话继续补充/确认；完成后我会回写工作记录。',
      ].join('\n'),
    )
    // 仍锚定到原节点；若无线索则锚新提示
    if (!node) {
      const last = activeThread.value.messages[activeThread.value.messages.length - 1]
      focusMessageId.value = last?.id ?? null
    }
  } else {
    pushAssistant(
      activeThread.value,
      `已从工作记录回到会话「${task.title}」。\n当前：${TASK_STATUS_LABEL[task.status]}` +
        (task.approval ? `\n审批节点：${task.approval.who}（${task.approval.rule}）` : '') +
        (task.resultRefs?.length ? `\n账本：${task.resultRefs.join(' · ')}` : ''),
    )
  }

  const clearId = focusMessageId.value
  const g = globalThis as typeof globalThis & { setTimeout?: (fn: () => void, ms: number) => number }
  g.setTimeout?.(() => {
    if (focusMessageId.value === clearId) focusMessageId.value = null
  }, 8000)
}

function openAdmin() {
  if (!canOpenAdmin.value) return
  adminOpen.value = true
  adminTab.value = mainPane.value === 'im' ? 'im' : 'biz-config'
  imStore.closeMatterCase()
}

function closeAdmin() {
  adminOpen.value = false
}

function startBizConfig(need: string) {
  const text = need.trim() || bizDraft.value.trim()
  if (!text) return
  bizDraft.value = text
  bizLog.value = [
    `需求：${text}`,
    'Agent 推荐组合：WMS·入库策略 + 审批节点「仓管主管」+ 资料库「入库 SOP」',
  ]
  bizPhase.value = 'recommend'
}

function advanceBiz(next: BizConfigPhase) {
  if (next === 'configure') {
    bizLog.value.push('进入配置向导：映射字段 · 审批人 · 试跑租户（Shadow）')
  }
  if (next === 'trial') {
    bizLog.value.push('试用环境已就绪：请在沙箱跑通一单入库，确认后再发布')
  }
  if (next === 'confirm') {
    bizLog.value.push('你已确认试用通过，准备按组织节点下发')
  }
  if (next === 'synced') {
    bizLog.value.push('已同步至「仓储中心」节点；相关员工下次会话可直接调用')
  }
  if (next === 'vendor') {
    const ticket: VendorTicket = {
      id: uid('vt'),
      title: bizDraft.value || '能力缺口协助',
      status: 'submitted',
      at: Date.now(),
    }
    vendorTickets.value.unshift(ticket)
    bizLog.value.push(`无合适组合 → 已创建厂商工单 ${ticket.id}`)
    adminTab.value = 'vendor'
  }
  bizPhase.value = next
}

function filteredAssets(kind: AssetItem['kind']) {
  return assets.filter((a) => a.kind === kind && a.jobPack === jobPack.value)
}

export const v2Store = {
  accountKind,
  orgRole,
  jobPack,
  threads,
  activeThreadId,
  activeThread,
  visibleThreads,
  draft,
  newThreadHint,
  mobileDrawerOpen,
  showAssets,
  assetTab,
  sideNavKey,
  mobileTab,
  adminOpen,
  adminTab,
  bizPhase,
  bizDraft,
  bizLog,
  vendorTickets,
  unread,
  sopChips,
  isEnterprise,
  canSeeObserve,
  allowedScopes,
  canOpenAdmin,
  isCompanyObserver,
  accountLabel,
  orgRoleLabel,
  jobLabel,
  mainPane,
  observeScope,
  drillDept,
  drillPerson,
  companyDepts,
  drillDeptOptions,
  companyPeople,
  canDrillDown,
  drillPathLabel,
  dateRange,
  customFrom,
  customTo,
  dateRangeLabel,
  DATE_RANGE_LABEL,
  statusFilter,
  taskSearchQuery,
  tasks,
  domainTasks,
  selectedTaskId,
  focusMessageId,
  scopedTasks,
  visibleTasks,
  filteredVisibleTasks,
  blockedCount,
  todaySummaryTasks,
  pickableWorkRecords,
  meName,
  myDept,
  sendText,
  sendVoice,
  sendImage,
  listImageScenes,
  injectSop,
  isFreshThread,
  selectThread,
  openMobileDrawer,
  closeMobileDrawer,
  newThread,
  setAccount,
  setOrgRole,
  setJob,
  setSideNav,
  setMainPane,
  setMobileTab,
  setObserveScope,
  drillToDept,
  drillToPerson,
  drillUp,
  setDateRange,
  setCustomDateRange,
  setStatusFilter,
  openObserve,
  openObserveHistory,
  openTask,
  startCollabFromSuggest,
  startCollabForTask,
  actOnCollabSuggest,
  sendWorkRecordFromAttach,
  bringWorkRecordToAssistant,
  openIm,
  openImForMatterTitle,
  resumeTaskSession,
  openAdmin,
  closeAdmin,
  startBizConfig,
  advanceBiz,
  filteredAssets,
  scopeLabel,
  TASK_STATUS_LABEL,
  taskNeedsMyAction,
  taskNeedsOthersCollab,
}
