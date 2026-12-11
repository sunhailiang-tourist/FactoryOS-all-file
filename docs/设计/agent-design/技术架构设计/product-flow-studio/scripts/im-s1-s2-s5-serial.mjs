/**
 * 同一进程串联：S2 现场核实 → S1 催办/补材料/回写 → S5 冷静期解散
 * 另验：S1 无异常卡回写、S5 纯审批群，互不串味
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

function live(id) {
  return imStore.conversations.value.find((c) => c.id === id)
}

console.log('Buddy v2 · S2→S1→S5 同群串联 + 旁路对照\n')

const matterId = `tk-serial-${Date.now()}`
v2Store.tasks.value.push({
  id: matterId,
  title: '串联自测 · 线体缺料',
  intent: 'S2',
  status: 'waiting_approval',
  initiator: '王班长',
  assigneeRole: 'workshop',
  dept: '生产车间',
  sessionId: 'th-ws-board',
  evidence: '停线待现场',
  updatedAt: Date.now(),
})

imStore.meId.value = 'c-wang'
const convId = imStore.startFromSuggest(
  {
    matterId,
    matterTitle: '串联自测 · 线体缺料',
    diagnosis: '停线缺料 Andon 串联',
    question: '@王班长 数量？',
    stakeholderIds: ['c-wang', 'c-zhang'],
    preferredKind: 'group',
    scene: 'andon',
    assistantThreadId: 'th-ws-board',
  },
  'workshop',
)
imStore.selectConv(convId)
const g0 = live(convId)
ok('S2 开群含异常卡+任务卡', !!(g0?.messages.some((m) => m.kind === 'andon_card') && g0?.messages.some((m) => m.kind === 'task_card')))
ok('S2 开群未待回写', imStore.awaitingRewrite(g0) === false)

imStore.claimAndon()
ok('S2 认领成功', imStore.findAndon(live(convId))?.ownerId === 'c-wang')

imStore.andonOnsiteOpen.value = true
imStore.submitAndonOnsite('matched')
const g1 = live(convId)
ok('S2 情况属实已记确认', !!imStore.findAndon(g1)?.confirmedAt)
ok('S2 核实后群仍 open', g1?.lifecycle === 'open' && !g1?.dissolved)
ok('S2 核实后必须回写', imStore.awaitingRewrite(g1) === true)
imStore.recordAction('归档')
ok(
  '核实后顶栏不能跳过回写',
  !imStore.closeConfirm.value && live(convId)?.lifecycle === 'open' && !live(convId)?.dissolved,
)
ok(
  'S2 核实不办结工作记录',
  v2Store.tasks.value.find((t) => t.id === matterId)?.status !== 'done',
)
ok('S2 队尾回写卡', imStore.liveTaskCard(g1)?.matterStatus === '待回写结案')
ok(
  'S1 三键在核实后仍可用',
  imStore.canMatterCardActions(g1, imStore.liveTaskCard(g1)),
)

imStore.recordAction('催办')
ok(
  'S1 催办写入时间线',
  (live(convId)?.timeline ?? []).some((t) => t.kind === 'nudge'),
)
imStore.recordAction('补材料')
ok(
  'S1 补材料有文件气泡',
  live(convId)?.messages.some((m) => m.kind === 'file' && m.text?.includes('补传')),
)

imStore.openRewritePreview()
ok('S1 打开回写层', !!imStore.rewritePreview.value)
if (imStore.rewritePreview.value) {
  imStore.rewritePreview.value.conclusion = '缺料已补齐，线体恢复'
}
imStore.confirmRewrite()
const g2 = live(convId)
ok('S5 回写后进入冷静期', g2?.lifecycle === 'settling' && g2?.dissolvePending && !g2?.dissolved)
ok('S5 待回写关闭', imStore.awaitingRewrite(g2) === false)
ok(
  'S5 工作记录办结',
  v2Store.tasks.value.find((t) => t.id === matterId)?.status === 'done',
)
ok(
  'S5 时间线有回写+办结',
  (g2?.timeline ?? []).some((t) => t.kind === 'rewrite') &&
    (g2?.timeline ?? []).some((t) => t.kind === 'close'),
)
ok(
  'S5 解散预告卡',
  g2?.messages.some((m) => m.kind === 'dissolve_notice'),
)
imStore.confirmAndonOnsite()
ok('S5 冷静期不能再现场确认', /已清算/.test(imStore.toast.value))

imStore.simulateDissolveDue(convId)
const g3 = live(convId)
ok('S5 到期自动解散', g3?.dissolved === true && g3?.lifecycle === 'closed')
ok(
  'S5 档案有自动解散',
  imStore.archives.value.some(
    (a) => a.convId === convId && a.action === '解散群' && /自动解散/.test(a.result),
  ),
)

imStore.meId.value = 'c-zhang'
const dxA17 = v2Store.threads.value.find((th) => th.id === 'th-wh-inbound')?.messages.find((m) => m.id === 'm-in-6')
v2Store.actOnCollabSuggest(dxA17.collabSuggest)
const a17 = imStore.findExistingByMatter('tk-wh-01')
imStore.selectConv(a17.id)
ok('旁路 S1 A-17 仍 open', a17?.lifecycle === 'open')
ok('旁路 A-17 无待回写（无现场确认）', imStore.awaitingRewrite(a17) === false)
imStore.openRewritePreview()
imStore.confirmRewrite()
ok(
  '旁路 S1 无异常卡仍可回写进 S5',
  a17?.lifecycle === 'settling' && a17?.dissolvePending,
)

const s5id = `tk-s5-only-${Date.now()}`
v2Store.tasks.value.push({
  id: s5id,
  title: '纯 S5 对照',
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
const id2 = imStore.startFromSuggest(
  {
    matterId: s5id,
    matterTitle: '纯 S5 对照',
    diagnosis: '待签批过账',
    question: '？',
    stakeholderIds: ['c-chen'],
    preferredKind: 'group',
    assistantThreadId: 'th-wh-inbound',
  },
  'warehouse',
)
imStore.selectConv(id2)
ok('旁路纯 S5 群无异常卡', !imStore.findAndon(live(id2)))
imStore.openRewritePreview()
imStore.confirmRewrite()
ok('旁路纯 S5 仍冷静期', live(id2)?.lifecycle === 'settling')
ok(
  '串联群解散后不影响对照群',
  live(convId)?.dissolved === true && live(id2)?.dissolved !== true,
)

console.log('')
if (fails.length) {
  console.error(`FAIL · ${fails.length} 项\n` + fails.map((f) => `  - ${f}`).join('\n'))
  process.exit(1)
}
console.log('PASS · S2→S1→S5 同群串联')
process.exit(0)
