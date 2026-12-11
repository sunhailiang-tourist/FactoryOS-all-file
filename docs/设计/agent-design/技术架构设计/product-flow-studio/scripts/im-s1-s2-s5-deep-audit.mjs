/**
 * S1 / S2 / S5 全量深度复盘：种子卫生 + 三场景动态闭环
 * 用法：cd product-flow-studio && ./node_modules/.bin/vite-node scripts/im-s1-s2-s5-deep-audit.mjs
 */
import { imStore } from '../src/buddy/versions/v2/mock/im/store.ts'
import { v2Store } from '../src/buddy/versions/v2/mock/store.ts'

const fails = []
function ok(name, cond, detail = '') {
  if (cond) console.log(`  ✓ ${name}`)
  else {
    fails.push(name + (detail ? ` · ${detail}` : ''))
    console.log(`  ✗ ${name}${detail ? ` · ${detail}` : ''}`)
  }
}

function stageKey(kind, label) {
  if (kind === 'nudge' || kind === 'evidence' || kind === 'timeout_note') return null
  if (kind === 'escalate' && /接应超时/.test(label)) return 'reassign_timeout'
  if (kind === 'escalate') return 'claim_escalate'
  return kind
}

function conv(id) {
  return imStore.conversations.value.find((c) => c.id === id)
}

function auditAiPush(c) {
  const prefix = c.id
  const ids = c.messages.map((m) => m.id)
  ok(`${prefix} 消息 id 不重复`, new Set(ids).size === ids.length)
  let mono = true
  for (let i = 1; i < c.messages.length; i++) {
    if (c.messages[i].at + 1 < c.messages[i - 1].at) {
      mono = false
      break
    }
  }
  ok(`${prefix} 消息时间序不倒流`, mono)
  const tl = c.timeline ?? []
  const keys = []
  for (const e of tl) {
    const k = stageKey(e.kind, e.label)
    if (k) keys.push(k)
  }
  ok(`${prefix} 阶段轨无重复阶段`, keys.length === new Set(keys).size)
  ok(
    `${prefix} 接应超时最多一格`,
    tl.filter((e) => e.label === '接应超时').length <= 1,
  )
  const missing = tl.filter((e) => e.msgId && !c.messages.some((m) => m.id === e.msgId))
  ok(`${prefix} 进度锚点消息存在`, missing.length === 0, missing.map((e) => e.msgId).join(','))
  ok(`${prefix} 有工作记录绑定`, !!c.matterId)
  ok(`${prefix} 来自助理`, c.originFromAssistant === true)
  ok(
    `${prefix} 入诊定位齐全`,
    !!(c.originLocator && c.originCaptureMsgId && c.originAssistantMsgId && c.assistantThreadId),
  )
  const cards = c.messages.filter((m) => m.kind === 'task_card' && m.matterId === c.matterId)
  if (c.lifecycle === 'open' || c.lifecycle === 'timeout_abnormal') {
    ok(`${prefix} 进行中有任务卡`, cards.length >= 1)
    const live = imStore.liveTaskCard(c)
    ok(`${prefix} 三键只挂最新任务卡`, !live || imStore.canMatterCardActions(c, live))
    const old = cards[0]
    if (cards.length > 1 && old) {
      ok(`${prefix} 历史任务卡无三键`, !imStore.canMatterCardActions(c, old))
    }
    ok(`${prefix} 种子未待回写`, imStore.awaitingRewrite(c) === false)
    ok(`${prefix} 未现场确认`, !imStore.findAndon(c)?.confirmedAt)
  }
  if (c.lifecycle === 'settling') {
    ok(`${prefix} 冷静期待解散`, !!c.dissolvePending && !c.dissolved)
    ok(`${prefix} 冷静期关闭待回写`, imStore.awaitingRewrite(c) === false)
    ok(`${prefix} 冷静期无三键`, !imStore.canMatterCardActions(c, imStore.liveTaskCard(c)))
  }
  if (c.lifecycle === 'closed') {
    ok(`${prefix} 已解散`, !!c.dissolved)
    ok(`${prefix} 已结案无待回写`, imStore.awaitingRewrite(c) === false)
  }
}

console.log('Buddy v2 · 深度复盘 A · 种子卫生\n')

const AI_PUSH = imStore.conversations.value.filter((c) => imStore.isAiPush(c))
ok('AI 推动群数量 ≥ 8', AI_PUSH.length >= 8, String(AI_PUSH.length))
for (const c of AI_PUSH) auditAiPush(c)

ok('RMA 超时群无异常卡（S1 挂起切片）', !imStore.findAndon(conv('im-g-rma-timeout')))
ok('S3 种子未预建对质群', !conv('im-g-rate'))
ok('S3 B 事项尚无推动群', !imStore.findExistingByMatter('tk-wh-s3-b'))
ok('S1 A-17 种子未预建群', !imStore.findExistingByMatter('tk-wh-01'))
ok('S1 紧急补料种子未预建群', !imStore.findExistingByMatter('tk-wh-05'))
ok('S1 报销种子未预建群', !imStore.findExistingByMatter('tk-fin-02'))
ok('S2 二号线种子未预建群', !imStore.findExistingByMatter('tk-ws-02'))
for (const id of ['im-g-line4', 'im-g-line5', 'im-g-line6', 'im-g-line7']) {
  ok(`${id} S2 有异常卡`, !!imStore.findAndon(conv(id)))
}
ok('规划 S6 Mock 有两条节点策略', imStore.slaPolicies.value.length === 2)

const dxA17 = v2Store.threads.value.find((th) => th.id === 'th-wh-inbound')?.messages.find((m) => m.id === 'm-in-6')
imStore.meId.value = 'c-zhang'
v2Store.setJob('warehouse')
v2Store.actOnCollabSuggest(dxA17.collabSuggest)
const a17 = imStore.findExistingByMatter('tk-wh-01')
ok('S1 接受建议后 A-17 open 可催办回写', a17?.lifecycle === 'open')
imStore.selectConv(a17.id)
imStore.recordAction('归档')
ok(
  'S1 未回写顶栏不得散',
  !imStore.closeConfirm.value && a17?.lifecycle === 'open' && !a17?.dissolved,
)
const dxUg = v2Store.threads.value.find((th) => th.id === 'th-wh-inbound')?.messages.find((m) => m.id === 'm-in-urgent')
v2Store.actOnCollabSuggest(dxUg.collabSuggest)
const urgent = imStore.findExistingByMatter('tk-wh-05')
ok(
  'S1 紧急补料可三键',
  imStore.canMatterCardActions(urgent, imStore.liveTaskCard(urgent)),
)
const dxL2 = v2Store.threads.value.find((th) => th.id === 'th-ws-board')?.messages.find((m) => m.id === 'm-bd-3')
imStore.meId.value = 'c-wang'
v2Store.setJob('workshop')
v2Store.actOnCollabSuggest(dxL2.collabSuggest)
const line2 = imStore.findExistingByMatter('tk-ws-02')
ok('S2 二号线待认领', !imStore.findAndon(line2)?.ownerId)
ok('S2 四号线已认领未确认', !!imStore.findAndon(conv('im-g-line4'))?.ownerId)
ok('S2 五号线待接应', imStore.findAndon(conv('im-g-line5'))?.pendingOffer?.status === 'pending')
ok('S2 六号线未认领升级', !!imStore.findAndon(conv('im-g-line6'))?.escalated)
ok(
  'S2 七号线接应超时一格且 Buddy AI',
  (conv('im-g-line7')?.timeline ?? []).filter((e) => e.label === '接应超时').length === 1 &&
    (conv('im-g-line7')?.timeline ?? []).find((e) => e.label === '接应超时')?.actorName === 'Buddy AI',
)
ok(
  'S2 七号线任务卡不在消息尾',
  conv('im-g-line7')?.messages.at(-1)?.kind !== 'task_card',
)
ok('S5 容器回收冷静期', conv('im-g-bin-cool')?.lifecycle === 'settling')
ok('S5 出库已解散', conv('im-g-out-done')?.dissolved === true)
ok('S5 质检人工解散', conv('im-g-qc-manual')?.dissolved === true)

console.log('\nBuddy v2 · 深度复盘 B · S1 动态\n')
imStore.selectConv(a17.id)
const s1Tl = a17.timeline.length
imStore.recordAction('催办')
ok('S1 催办追加过程格', a17.timeline.length === s1Tl + 1)
imStore.recordAction('补材料')
ok('S1 补材料有文件', a17.messages.some((m) => m.kind === 'file' && /补传/.test(m.text ?? '')))
imStore.openRewritePreview()
imStore.confirmRewrite()
ok('S1 回写进入冷静期', a17?.lifecycle === 'settling')
ok('S1 回写后待回写关闭', imStore.awaitingRewrite(a17) === false)

console.log('\nBuddy v2 · 深度复盘 C · S2 动态（含二次超时去重）\n')
const matterId = `tk-deep-${Date.now()}`
v2Store.tasks.value.push({
  id: matterId,
  title: '深度复盘线体',
  intent: 'S2',
  status: 'waiting_approval',
  initiator: '王班长',
  assigneeRole: 'workshop',
  dept: '生产车间',
  sessionId: 'th-ws-board',
  evidence: '停线',
  updatedAt: Date.now(),
})
imStore.meId.value = 'c-wang'
const sid = imStore.startFromSuggest(
  {
    matterId,
    matterTitle: '深度复盘线体',
    diagnosis: '停线缺料 Andon',
    question: '@王班长 数量？',
    stakeholderIds: ['c-wang', 'c-zhang'],
    preferredKind: 'group',
    scene: 'andon',
    assistantThreadId: 'th-ws-board',
  },
  'workshop',
)
imStore.selectConv(sid)
ok('S2 开场有异常卡+任务卡', !!(imStore.findAndon(imStore.activeConv.value) && imStore.liveTaskCard(imStore.activeConv.value)))
imStore.claimAndon()
imStore.reassignAndon('c-liu')
imStore.openMatterCase(matterId)
imStore.simulateReassignTimeout()
ok(
  'S2 第一次超时一格',
  (imStore.activeConv.value.timeline ?? []).filter((e) => e.label === '接应超时').length === 1,
)
imStore.reassignAndon('c-chen')
imStore.simulateReassignTimeout()
ok(
  'S2 第二次超时仍一格',
  (imStore.activeConv.value.timeline ?? []).filter((e) => e.label === '接应超时').length === 1,
)
imStore.submitAndonOnsite('matched')
ok('S2 核实不办结', imStore.activeConv.value.lifecycle === 'open' || imStore.activeConv.value.lifecycle === 'timeout_abnormal')
ok('S2 必须回写', imStore.awaitingRewrite(imStore.activeConv.value) === true)
ok('S2 队尾回写卡', imStore.liveTaskCard(imStore.activeConv.value)?.matterStatus === '待回写结案')
ok(
  'S2 开场卡无三键',
  !imStore.canMatterCardActions(
    imStore.activeConv.value,
    imStore.activeConv.value.messages.find((m) => m.kind === 'task_card'),
  ),
)
ok(
  'S2 工作记录未 done',
  v2Store.tasks.value.find((t) => t.id === matterId)?.status !== 'done',
)
imStore.openRewritePreview()
if (imStore.rewritePreview.value) imStore.rewritePreview.value.conclusion = '深度复盘已处置'
imStore.confirmRewrite()
ok('S2→S5 回写冷静期', imStore.activeConv.value.lifecycle === 'settling')
imStore.simulateDissolveDue(sid)
ok('S2→S5 到期解散', conv(sid)?.dissolved === true)

console.log('\nBuddy v2 · 深度复盘 D · S5 纯审批对照\n')
const s5id = `tk-deep-s5-${Date.now()}`
v2Store.tasks.value.push({
  id: s5id,
  title: '深度 S5',
  intent: 'S5',
  status: 'waiting_approval',
  initiator: '张仓管',
  assigneeRole: 'warehouse',
  dept: '仓储中心',
  sessionId: 'th-wh-inbound',
  evidence: '待签',
  updatedAt: Date.now(),
})
imStore.meId.value = 'c-zhang'
const id5 = imStore.startFromSuggest(
  {
    matterId: s5id,
    matterTitle: '深度 S5',
    diagnosis: '待签批过账',
    question: '？',
    stakeholderIds: ['c-chen'],
    preferredKind: 'group',
    assistantThreadId: 'th-wh-inbound',
  },
  'warehouse',
)
imStore.selectConv(id5)
ok('S5 无异常卡', !imStore.findAndon(conv(id5)))

const kw = `tk-deep-kw-${Date.now()}`
v2Store.tasks.value.push({
  id: kw,
  title: '入库缺料待签批',
  intent: 'S1',
  status: 'waiting_approval',
  initiator: '张仓管',
  assigneeRole: 'warehouse',
  dept: '仓储中心',
  sessionId: 'th-wh-inbound',
  evidence: '关键字',
  updatedAt: Date.now(),
})
const kwConvId = imStore.startFromSuggest(
  {
    matterId: kw,
    matterTitle: '入库缺料待签批',
    diagnosis: '线体缺料 Andon 但未声明 scene',
    question: '？',
    stakeholderIds: ['c-chen'],
    preferredKind: 'group',
    assistantThreadId: 'th-wh-inbound',
  },
  'warehouse',
)
ok('诊断含 Andon 字样无 scene 仍无异常卡', !imStore.findAndon(conv(kwConvId)))
imStore.selectConv(id5)
imStore.openRewritePreview()
imStore.confirmRewrite()
ok('S5 冷静期', conv(id5)?.lifecycle === 'settling')
ok('S5 工作记录 done', v2Store.tasks.value.find((t) => t.id === s5id)?.status === 'done')
imStore.simulateDissolveDue(id5)
ok('S5 自动解散', conv(id5)?.dissolved === true)

console.log('\nBuddy v2 · 深度复盘 E · 规划 S6 SLA Mock（非 Demo S5）\n')
const remindBefore = imStore.archives.value.filter((a) => a.action === '自动提醒').length
imStore.selectConv(urgent.id)
ok('S6 演示前紧急补料仍 open', urgent?.lifecycle === 'open')
ok(
  'S6 策略绑 A-17',
  imStore.slaPolicies.value.find((x) => x.id === 'sla-approval')?.boundMatterId === 'tk-wh-01',
)
imStore.runSlaTick('sla-approval')
ok(
  'S6 模拟周期写入自动提醒档案（绑定 A-17）',
  imStore.archives.value.filter((a) => a.action === '自动提醒').length > remindBefore &&
    imStore.archives.value.some(
      (a) => a.action === '自动提醒' && a.matterId === 'tk-wh-01',
    ),
)
ok(
  'S6 不误伤当前打开的紧急补料群',
  urgent?.lifecycle === 'open' && !urgent?.dissolved,
)
ok(
  'S6 紧急补料三键仍可点',
  imStore.canMatterCardActions(urgent, imStore.liveTaskCard(urgent)),
)
// 本脚本前段可能已把 A-17 推到 settling；tick 不得因此误伤补料（上项已断言）
ok(
  'S6 事件档案选中绑定事项 A-17',
  imStore.selectedMatterId.value === 'tk-wh-01',
)

console.log('')
if (fails.length) {
  console.error(`FAIL · ${fails.length} 项\n` + fails.map((f) => `  - ${f}`).join('\n'))
  process.exit(1)
}
console.log('PASS · S1/S2/S5 深度复盘')
process.exit(0)
