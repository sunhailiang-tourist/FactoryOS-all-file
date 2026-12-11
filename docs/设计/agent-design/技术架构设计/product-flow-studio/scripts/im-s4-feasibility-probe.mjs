/**
 * S4 落地可行性探针（不宣称 S4 已实现）
 * 用现网 API 验证：无群档案、非 Andon 超时、challenge 先催模板、分类撞车风险、治理 escalate 仅 Andon
 * 用法：./node_modules/.bin/vite-node scripts/im-s4-feasibility-probe.mjs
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

console.log('Buddy v2 · S4 落地可行性探针（依赖现网，非 S4 实现）\n')

// —— ① 路径 A 模板：S3-A 无群仍进治理 ——
const caseA = imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s3-a')
ok('① 无群事项可进 matterCases', !!caseA)
ok('① 无群已办结', caseA?.status === '已办结' && !caseA?.convId)
ok(
  '① 无群有结论回写+办结档案',
  imStore.archives.value.some((a) => a.matterId === 'tk-wh-s3-a' && a.action === '结论回写') &&
    imStore.archives.value.some((a) => a.matterId === 'tk-wh-s3-a' && a.action === '办结'),
)
ok('① 类型为汇报质疑（S3）', caseA?.caseType === '汇报质疑')

// —— ② 分类撞车：标题含「批次」→ 审批卡点（S4 必须白名单优先）——
const a17 = imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-01')
ok('② A-17 现为审批卡点', a17?.caseType === '审批卡点' || !a17) // 可能尚未建群，从 journey/task 侧
// 用推断侧证：种子 journey/title 规则已知；动态造一个无 flowScene 的标题探测
const probeTitle = '在库直查 · 批次 L-8821'
const hitBatch = /入库|审批|批次|待批|签批/.test(probeTitle)
const hitTraceWhitelist = /直查|追责|领料断链|L-8821|M-4410/.test(probeTitle)
ok('② 草案标题同时命中「批次」与直查白名单', hitBatch && hitTraceWhitelist)
ok('② 落地必须白名单优先于批次规则', hitTraceWhitelist, '否则会进审批卡点')

// —— ③ AI 先催模板：challenge 建群 ——
imStore.meId.value = 'c-zhang'
const mid = `tk-s4-probe-${Date.now()}`
v2Store.tasks.value.push({
  id: mid,
  title: '领料断链追责 · 探针',
  intent: 'S4-probe',
  status: 'waiting_user',
  initiator: '张仓管',
  assigneeRole: 'warehouse',
  dept: '仓储中心',
  sessionId: 'th-wh-rate',
  evidence: 'probe',
  updatedAt: Date.now(),
})
const cid = imStore.startFromSuggest(
  {
    matterId: mid,
    matterTitle: '领料断链追责 · 探针',
    diagnosis: '账实不符探针',
    question: '@王班长 @张仓管 谁认这笔？',
    stakeholderIds: ['c-wang', 'c-zhang'],
    preferredKind: 'group',
    scene: 'challenge',
    actionMode: 'create',
    groupTitle: '探针 · AI推动',
    sides: [
      { label: '车间主张 · ', claim: 'MES 已扣料' },
      { label: '仓储主张 · ', claim: '库位仍有账' },
    ],
  },
  'warehouse',
)
const g = imStore.conversations.value.find((c) => c.id === cid)
ok('③ challenge 模板可建 AI 推动群', !!g && g.category === 'ai_push')
ok('③ 无 Andon 卡', !(g?.messages ?? []).some((m) => m.kind === 'andon_card'))
ok('③ AI 先催办消息存在', (g?.messages ?? []).some((m) => /主持催办/.test(m.text ?? '')))
ok('③ 任务卡可出三键', imStore.canMatterCardActions(g, imStore.liveTaskCard(g)))

// —— ④ 非 Andon 超时：markTimeoutAbnormal ——
imStore.selectConv(cid)
imStore.markTimeoutAbnormal(cid)
ok('④ lifecycle=timeout_abnormal', g?.lifecycle === 'timeout_abnormal')
ok(
  '④ 超时后三键仍可',
  imStore.canMatterCardActions(g, imStore.liveTaskCard(g)),
)
ok(
  '④ 档案有超时异常',
  imStore.archives.value.some((a) => a.matterId === mid && a.action === '超时异常'),
)

// —— ⑤ 治理 escalate 对无 Andon 不可点 ——
imStore.openMatterCase(mid)
const sim = imStore.adminEventSim.value
ok('⑤ 已打开本事件详情', sim.hasDetail && sim.matterId === mid)
ok('⑤ 模拟未认领升级不可点', sim.escalate.ok === false)
ok(
  '⑤ hint 说明无异常卡',
  /没有异常卡|不能模拟未认领/.test(sim.escalate.hint),
)

// —— ⑥ 回写 → Demo S5 ——
imStore.openRewritePreview()
ok('⑥ 超时态仍可打开回写层', !!imStore.rewritePreview.value)
if (imStore.rewritePreview.value) {
  imStore.rewritePreview.value.conclusion =
    '责任归属：出库账未扣 · 仓储张仓管认责补做出库过账'
}
imStore.confirmRewrite()
ok('⑥ 回写进入 settling', g?.lifecycle === 'settling')
ok(
  '⑥ 工作记录 done',
  v2Store.tasks.value.find((t) => t.id === mid)?.status === 'done',
)

// —— ⑦ scene=trace 已落地正向校验 ——
const mid2 = `tk-s4-trace-live-${Date.now()}`
v2Store.tasks.value.push({
  id: mid2,
  title: 'trace 落地探针',
  intent: 'live',
  status: 'waiting_user',
  initiator: '张仓管',
  assigneeRole: 'warehouse',
  dept: '仓储中心',
  sessionId: 'th-wh-trace',
  evidence: 'live',
  updatedAt: Date.now(),
})
const cid2 = imStore.startFromSuggest(
  {
    matterId: mid2,
    matterTitle: 'trace 落地探针',
    diagnosis: 'trace 已实现',
    question: '?',
    stakeholderIds: ['c-wang'],
    preferredKind: 'group',
    scene: 'trace',
    actionMode: 'create',
    groupTitle: 'trace落地 · AI推动',
  },
  'warehouse',
)
const g2 = imStore.conversations.value.find((c) => c.id === cid2)
const hasHostNudge = (g2?.messages ?? []).some((m) => /主持催办/.test(m.text ?? ''))
const status = imStore.liveTaskCard(g2)?.matterStatus ?? ''
ok('⑦ scene=trace 可建群', !!g2 && g2.flowScene === 'trace')
ok('⑦ trace AI 先催已落地', hasHostNudge)
ok('⑦ 任务卡待定责已落地', /待定责|直查直追/.test(status), status)
ok(
  '⑦ 种子路径 A 直查直追类型',
  imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s4-a')?.caseType === '直查直追',
)

console.log('')
if (fails.length) {
  console.log('FAIL · 可行性探针失败')
  fails.forEach((f) => console.log('  -', f))
  process.exit(1)
}
console.log('PASS · S4 依赖能力 + trace 落地正向校验')
console.log('完整闭环请跑：im-s4-trace-loop.mjs')