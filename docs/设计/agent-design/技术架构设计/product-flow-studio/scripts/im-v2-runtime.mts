/**
 * Buddy v2 IM · 运行时业务闭环自测（vite-node）
 * cd product-flow-studio && npx --yes vite-node scripts/im-v2-runtime.mts
 */
import { imStore } from '../src/buddy/versions/v2/mock/im/store'
import { registerImAssistantBridge } from '../src/buddy/versions/v2/mock/im/bridge'

const logs: string[] = []
const assistantInbox: { threadId: string; brief: string }[] = []

registerImAssistantBridge({
  ingestAutoSync: (p) => {
    assistantInbox.push({ threadId: p.assistantThreadId, brief: p.brief })
  },
  openAssistantOnly: (id) => {
    logs.push(`openOnly:${id}`)
  },
  openAssistantWithBrief: (p) => {
    logs.push(`openBrief:${p.assistantThreadId}:${p.brief.slice(0, 20)}`)
  },
  getMatterSnapshot: (matterId) => ({
    matterId,
    title: matterId,
    status: 'waiting_approval',
    statusLabel: '待审批',
    evidence: '运行时自测',
  }),
  applyMatterRewrite: () => true,
  applyMatterDone: () => true,
})

function assert(name: string, cond: boolean) {
  if (!cond) throw new Error(`ASSERT ${name}`)
  console.log(`  ✓ ${name}`)
}

console.log('Buddy v2 IM · 运行时闭环\n')

// 1) 种子厚度
assert('可见会话 ≥ 3', imStore.visibleConversations.value.length >= 3)
assert('有 AI 推动群', imStore.visibleConversations.value.some((c) => imStore.isAiPush(c)))
assert('有普通群', imStore.visibleConversations.value.some((c) => c.category === 'normal_group'))
assert('有单聊', imStore.visibleConversations.value.some((c) => c.category === 'dm'))
assert('行程 ≥ 2', imStore.journeys.value.length >= 2)
assert('有行政异常', imStore.abnormalJourneys.value.length >= 1)
assert('档案非空', imStore.archives.value.length >= 3)

// 2) 单条转发：原样一条
const src = imStore.visibleConversations.value.find((c) =>
  c.messages.some((m) => m.kind === 'text' || m.kind === 'file'),
)
assert('有可转发会话', !!src)
imStore.selectConv(src!.id)
const singles = src!.messages.filter((m) => m.kind !== 'system').slice(0, 1)
imStore.selectedMsgIds.value = singles.map((m) => m.id)
imStore.selectMode.value = true
imStore.forwardSelected()
assert('转发面板打开', imStore.forwardOpen.value === true)
const target = imStore.forwardTargets.value[0]
assert('有转发目标', !!target)
const before = target!.messages.length
imStore.confirmForward(target!.id, 'warehouse')
assert('单条写入 1 条', target!.messages.length === before + 1)
assert('转发后仍停在当前会话', imStore.activeConvId.value === src!.id)

// 2b) 多选合并转发：只进一张聊天记录包，不铺开
imStore.selectConv(src!.id)
const multi = src!.messages.filter((m) => m.kind !== 'system').slice(0, 3)
assert('可多选 ≥2 条', multi.length >= 2)
imStore.selectedMsgIds.value = multi.map((m) => m.id)
imStore.selectMode.value = true
imStore.forwardSelected()
const target2 = imStore.forwardTargets.value.find((t) => t.id !== src!.id)!
const before2 = target2.messages.length
imStore.confirmForward(target2.id, 'warehouse')
const added = target2.messages.length - before2
assert('合并转发只增 1 条消息', added === 1)
const packMsg = target2.messages[target2.messages.length - 1]!
assert('类型为 chat_record', packMsg.kind === 'chat_record')
assert('包内有角色行', (packMsg.recordItems?.length ?? 0) >= 2)
assert(
  '角色名可区分',
  !!packMsg.recordItems?.every((l) => l.fromName && l.text),
)

// 3) 从助理发起协同 → 自动同步
assistantInbox.length = 0
const newId = imStore.startFromSuggest(
  {
    matterId: 'tk-selftest-01',
    matterTitle: '自测事项 · 缺附件',
    diagnosis: '自测诊断：缺质检页',
    question: '@陈主管 何时补齐？',
    stakeholderIds: ['c-chen', 'c-zhao'],
    preferredKind: 'group',
    assistantThreadId: 'th-wh-inbound',
  },
  'warehouse',
)
assert('建群成功', !!newId)
const created = imStore.conversations.value.find((c) => c.id === newId)!
assert('强制 AI 推动群', created.kind === 'group' && created.category === 'ai_push')
assert('含 Buddy AI 主持', created.memberIds.includes('buddy-ai'))
assert('AI 为群主', created.members.some((m) => m.contactId === 'buddy-ai' && m.role === 'owner'))
assert('建群自动同步助理', assistantInbox.some((x) => x.threadId === 'th-wh-inbound'))

// 3b) 普通群/单聊无事项动作
const plain = imStore.conversations.value.find((c) => c.category === 'dm')!
imStore.selectConv(plain.id)
imStore.recordAction('催办')
assert('单聊不可催办', !plain.messages.some((m) => m.kind === 'system' && m.text.includes('催办') && m.at > Date.now() - 2000))


// 4) 关键节点催办 → 同步（切回 AI 推动群）
assistantInbox.length = 0
imStore.selectConv(newId)
imStore.recordAction('催办')
assert('催办同步助理', assistantInbox.length >= 1)

// 5) 双入口
imStore.returnToAssistant()
assert('回到助理', logs.some((l) => l.startsWith('openOnly:th-wh-inbound')))
imStore.askAssistantWithCore()
assert('带核心信息', logs.some((l) => l.startsWith('openBrief:th-wh-inbound')))

// 6) 办结 → 散群 + 普通行程
assistantInbox.length = 0
const openGroup = imStore.conversations.value.find(
  (c) => c.id === newId && c.kind === 'group' && !c.dissolved,
)!
assert('自测群仍在', !!openGroup)
imStore.selectConv(openGroup.id)
imStore.openRewritePreview()
if (imStore.rewritePreview.value) imStore.rewritePreview.value.conclusion = '自测办结结论'
imStore.confirmRewrite()
imStore.closeMatterNormal(openGroup.id, '自测办结结论')
assert('群已解散', openGroup.dissolved === true)
assert('生命周期 closed', openGroup.lifecycle === 'closed')
assert('办结同步助理', assistantInbox.some((x) => x.brief.includes('办结') || x.brief.includes('结论')))
assert('行程有普通记录', imStore.journeys.value.some((j) => j.convId === openGroup.id && j.level === 'normal'))

// 7) 超时异常 → 留群
const live = imStore.visibleConversations.value.find(
  (c) => c.originFromAssistant && c.lifecycle === 'open' && c.kind === 'group',
)
if (live) {
  imStore.selectConv(live.id)
  imStore.markTimeoutAbnormal(live.id)
  assert('超时不解散', live.dissolved !== true)
  assert('超时异常态', live.lifecycle === 'timeout_abnormal')
  assert('行政异常台账', imStore.abnormalJourneys.value.some((j) => j.convId === live.id))
} else {
  // RMA 种子已是 timeout
  const rma = imStore.conversations.value.find((c) => c.id === 'im-g-rma-timeout')!
  assert('RMA 超时群未解散', rma && !rma.dissolved && rma.lifecycle === 'timeout_abnormal')
}

console.log('\nPASS · IM 运行时闭环全部通过')
