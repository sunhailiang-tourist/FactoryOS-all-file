/**
 * Ax Buddy Mock 数据仓
 * 作用：全流程可点击演示状态（个人/企业 · Agent · IM · 组织 · 角色 · 企业码）
 * 上游：Buddy UI 读写 · 下游：无真实 API
 */
import { computed, reactive, ref } from 'vue'
import {
  LANE_LABEL,
  SEED_AGENT_CHATS,
  SEED_AGENTS,
  SEED_ENTERPRISES,
  SEED_IM,
  SEED_ORG,
  SEED_ROLE_TASKS,
} from './seed'
import type {
  BuddyMode,
  BuddyToast,
  ChatTurn,
  NavPane,
  RoleLane,
} from './types'

function nowLabel() {
  const d = new Date()
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

function uid(prefix: string) {
  return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`
}

const agents = reactive(structuredClone(SEED_AGENTS))
const agentChats = reactive(
  structuredClone(SEED_AGENT_CHATS) as Record<string, ChatTurn[]>,
)
const org = reactive(structuredClone(SEED_ORG))
const imThreads = reactive(structuredClone(SEED_IM))
const enterprises = reactive(structuredClone(SEED_ENTERPRISES))
const roleTasks = reactive(structuredClone(SEED_ROLE_TASKS))

const mode = ref<BuddyMode>('enterprise')
const enterpriseId = ref(enterprises[0]!.id)
const pane = ref<NavPane>('home')
const roleLane = ref<RoleLane>('oa')
const selectedAgentId = ref(agents[0]!.id)
const selectedImId = ref(imThreads[0]!.id)
const selectedOrgId = ref('u-li')
const draft = ref('')
const imDraft = ref('')
const joinCodeInput = ref('')
const toasts = ref<BuddyToast[]>([])
const qrRevealed = ref(false)
const personalNotes = ref([
  { id: 'pn1', text: '个人待办：整理本周会议纪要' },
  { id: 'pn2', text: '个人 Agent：稍后提醒买机票' },
])

const currentEnterprise = computed(
  () => enterprises.find((e) => e.id === enterpriseId.value) ?? enterprises[0]!,
)

const selectedAgent = computed(
  () => agents.find((a) => a.id === selectedAgentId.value) ?? agents[0]!,
)

const agentChat = computed(() => {
  const id = selectedAgentId.value
  if (!agentChats[id]) agentChats[id] = []
  return agentChats[id]!
})

const selectedIm = computed(
  () => imThreads.find((t) => t.id === selectedImId.value) ?? imThreads[0]!,
)

const roleLaneTasks = computed(() =>
  roleTasks.filter((t) => t.lane === roleLane.value),
)

const unreadTotal = computed(() =>
  imThreads.reduce((n, t) => n + t.unread, 0),
)

function pushToast(text: string) {
  const id = uid('toast')
  toasts.value = [...toasts.value, { id, text }]
  window.setTimeout(() => {
    toasts.value = toasts.value.filter((t) => t.id !== id)
  }, 2600)
}

function setMode(next: BuddyMode) {
  mode.value = next
  if (next === 'personal') {
    pane.value = 'home'
    pushToast('已切到个人空间（Mock）')
  } else {
    pushToast(`已进入企业 · ${currentEnterprise.value.name}`)
  }
}

function setEnterprise(id: string) {
  const hit = enterprises.find((e) => e.id === id)
  if (!hit) return
  enterpriseId.value = id
  mode.value = 'enterprise'
  pushToast(`切换企业 · ${hit.name}`)
}

function openAgent(id: string) {
  selectedAgentId.value = id
  pane.value = 'agents'
}

function confirmAgentAction(turnId: string) {
  const chat = agentChats[selectedAgentId.value]
  if (!chat) return
  const turn = chat.find((t) => t.id === turnId)
  if (!turn?.confirm || turn.confirm.done) return
  turn.confirm.done = true
  const ag = agents.find((a) => a.id === selectedAgentId.value)
  if (ag) {
    ag.status = 'idle'
    ag.lastHint = `已确认：${turn.confirm.label}`
  }
  chat.push({
    id: uid('sys'),
    role: 'system',
    text: `✓ ${turn.confirm.label} · Shadow 演示完成（无真实写库）`,
    at: nowLabel(),
  })
  pushToast('人确认落地 · Mock 成功')
}

function sendAgentMessage() {
  const text = draft.value.trim()
  if (!text) return
  const id = selectedAgentId.value
  if (!agentChats[id]) agentChats[id] = []
  agentChats[id]!.push({
    id: uid('u'),
    role: 'user',
    text,
    at: nowLabel(),
  })
  draft.value = ''
  window.setTimeout(() => {
    agentChats[id]!.push({
      id: uid('a'),
      role: 'agent',
      text: `（Mock）已收到：「${text.slice(0, 40)}${text.length > 40 ? '…' : ''}」。可继续点左侧 Agent 或切角色台。`,
      at: nowLabel(),
    })
  }, 420)
}

function openIm(id: string) {
  selectedImId.value = id
  pane.value = 'im'
  const t = imThreads.find((x) => x.id === id)
  if (t) t.unread = 0
}

function sendIm() {
  const text = imDraft.value.trim()
  if (!text || !selectedIm.value) return
  selectedIm.value.messages.push({
    id: uid('im'),
    role: 'user',
    text,
    at: nowLabel(),
  })
  selectedIm.value.preview = text
  imDraft.value = ''
  window.setTimeout(() => {
    selectedIm.value.messages.push({
      id: uid('imr'),
      role: 'agent',
      text: '（Mock 对方）收到，稍后回复。',
      at: nowLabel(),
    })
    selectedIm.value.preview = '（Mock 对方）收到，稍后回复。'
  }, 500)
}

function selectOrg(id: string) {
  selectedOrgId.value = id
  pane.value = 'org'
}

function startImWithOrg(name: string) {
  const existing = imThreads.find((t) => t.title === name && t.kind === 'direct')
  if (existing) {
    openIm(existing.id)
    return
  }
  const id = uid('im')
  imThreads.unshift({
    id,
    title: name,
    kind: 'direct',
    unread: 0,
    preview: '新会话',
    messages: [
      {
        id: uid('s'),
        role: 'system',
        text: `已与 ${name} 建立会话（Mock）`,
        at: nowLabel(),
      },
    ],
  })
  openIm(id)
  pushToast(`已打开与 ${name} 的会话`)
}

function advanceRoleTask(taskId: string) {
  const t = roleTasks.find((x) => x.id === taskId)
  if (!t) return
  if (t.status === 'todo') t.status = 'doing'
  else if (t.status === 'doing') t.status = 'done'
  pushToast(`${t.title} → ${t.status}`)
}

function revealQr() {
  qrRevealed.value = true
  pushToast('企业邀请码已展示（Mock）')
}

function rotateInviteCode() {
  const ent = currentEnterprise.value
  ent.inviteCode = `HS-${Math.random().toString(36).slice(2, 6).toUpperCase()}-${Date.now().toString().slice(-4)}`
  qrRevealed.value = true
  pushToast(`新邀请码 · ${ent.inviteCode}`)
}

function joinByCode() {
  const code = joinCodeInput.value.trim().toUpperCase()
  if (!code) {
    pushToast('请输入邀请码')
    return
  }
  const hit = enterprises.find((e) => e.inviteCode.toUpperCase() === code)
  if (hit) {
    setEnterprise(hit.id)
    joinCodeInput.value = ''
    pane.value = 'home'
    return
  }
  // 演示：任意码也可「加入」虚拟企业
  const neo = {
    id: uid('ent'),
    name: `扫码加入 · ${code.slice(0, 8)}`,
    industry: '演示接入',
    memberCount: 1,
    inviteCode: code,
    roles: ['oa' as RoleLane],
  }
  enterprises.push(neo)
  setEnterprise(neo.id)
  joinCodeInput.value = ''
  pane.value = 'home'
  pushToast('已用企业码加入（Mock 新企业）')
}

function addPersonalNote(text: string) {
  const t = text.trim()
  if (!t) return
  personalNotes.value = [{ id: uid('pn'), text: t }, ...personalNotes.value]
  pushToast('个人空间已记下')
}

export const buddyStore = {
  agents,
  org,
  imThreads,
  enterprises,
  roleTasks,
  mode,
  enterpriseId,
  pane,
  roleLane,
  selectedAgentId,
  selectedImId,
  selectedOrgId,
  draft,
  imDraft,
  joinCodeInput,
  toasts,
  qrRevealed,
  personalNotes,
  currentEnterprise,
  selectedAgent,
  agentChat,
  selectedIm,
  roleLaneTasks,
  unreadTotal,
  LANE_LABEL,
  setMode,
  setEnterprise,
  openAgent,
  confirmAgentAction,
  sendAgentMessage,
  openIm,
  sendIm,
  selectOrg,
  startImWithOrg,
  advanceRoleTask,
  revealQr,
  rotateInviteCode,
  joinByCode,
  addPersonalNote,
  pushToast,
}

export type BuddyStore = typeof buddyStore
