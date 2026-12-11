/**
 * S4 · 直查直追：助理查结不建群 + 追责群无 Andon + AI 先催 + 未定责超时 + 回写进 Demo S5
 * 用法：cd product-flow-studio && ./node_modules/.bin/vite-node scripts/im-s4-trace-loop.mjs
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

console.log('Buddy v2 · S4 直查直追闭环\n')

const taskA = v2Store.tasks.value.find((t) => t.id === 'tk-wh-s4-a')
const taskB = v2Store.tasks.value.find((t) => t.id === 'tk-wh-s4-b')
const th = v2Store.threads.value.find((t) => t.id === 'th-wh-trace')
ok('路径 A 工作记录已办结', taskA?.status === 'done')
ok(
  '路径 A 无 AI 推动群',
  !imStore.conversations.value.some((c) => c.matterId === 'tk-wh-s4-a' && imStore.isAiPush(c)),
)
ok(
  '路径 A 档案查结',
  imStore.archives.value.some(
    (a) => a.matterId === 'tk-wh-s4-a' && a.action === '结论回写' && /查结/.test(a.result),
  ),
)
ok(
  '路径 A 诊断无建群 CTA',
  th?.messages.find((m) => m.id === 'm-tr-a-dx') &&
    !th.messages.find((m) => m.id === 'm-tr-a-dx')?.collabSuggest,
)
ok(
  '路径 A 事件类型直查直追',
  imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s4-a')?.caseType === '直查直追',
)
ok(
  '路径 A 事件已办结无群',
  imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s4-a')?.status === '已办结' &&
    !imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s4-a')?.convId,
)
ok(
  '路径 A 带回填助理线程',
  imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s4-a')?.assistantThreadId ===
    'th-wh-trace',
)

const dxB = th?.messages.find((m) => m.id === 'm-tr-b-dx')
ok('路径 B 种子未预建群', !imStore.findExistingByMatter('tk-wh-s4-b'))
ok(
  '路径 B 诊断卡为追责建议',
  dxB?.collabSuggest?.actionMode === 'create' &&
    dxB?.collabSuggest?.scene === 'trace' &&
    dxB?.collabSuggest?.ctaLabel === '接受建议并追责',
)
ok(
  '路径 B 事件类型直查直追',
  imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s4-b')?.caseType === '直查直追',
)

// A-17 回归：分类不被直查白名单误伤
const a17Case = imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-01')
ok(
  '回归 A-17 仍审批卡点或尚无案（未建群）',
  !a17Case || a17Case.caseType === '审批卡点' || a17Case.caseType === '事项协同',
)
ok(
  '回归 S3-A 仍汇报质疑',
  imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s3-a')?.caseType === '汇报质疑',
)

imStore.meId.value = 'c-zhang'
v2Store.actOnCollabSuggest(dxB.collabSuggest)
const chase = imStore.conversations.value.find(
  (c) => c.matterId === 'tk-wh-s4-b' && imStore.isAiPush(c),
)
ok('路径 B 接受后才有追责群', !!chase && chase.lifecycle === 'open')
ok('路径 B flowScene=trace', chase?.flowScene === 'trace')
ok('路径 B 无异常卡', !imStore.findAndon(chase))
ok('路径 B 有任务卡三键', imStore.canMatterCardActions(chase, imStore.liveTaskCard(chase)))
ok(
  '路径 B 含车间与仓管',
  chase?.memberIds.includes('c-wang') && chase?.memberIds.includes('c-zhang'),
)
ok('路径 B 群内有分歧拆分', (chase?.messages ?? []).some((m) => /分歧拆分/.test(m.text ?? '')))
ok('路径 B 由 AI 先催办', (chase?.messages ?? []).some((m) => /主持催办/.test(m.text ?? '')))
ok(
  '路径 B 任务卡待定责',
  /待定责|直查直追/.test(imStore.liveTaskCard(chase)?.matterStatus ?? ''),
)
ok(
  '路径 B 回助理应变回群',
  imStore.resolveCollabSuggest(dxB.collabSuggest).actionMode === 'return' &&
    imStore.resolveCollabSuggest(dxB.collabSuggest).ctaLabel === '回到追责协同',
)
ok(
  '路径 B 工作记录名=群名',
  taskB?.title === chase.title && chase.matterTitle === chase.title,
)

imStore.openMatterCase('tk-wh-s4-b')
ok('治理详情可开追责事件', imStore.adminEventSim.value.matterId === 'tk-wh-s4-b')
ok('Andon 升级不可点', imStore.adminEventSim.value.escalate.ok === false)
ok('未定责超时可点', imStore.adminEventSim.value.traceTimeout.ok === true)
imStore.simulateTraceTimeout()
ok('模拟后 lifecycle=timeout_abnormal', chase?.lifecycle === 'timeout_abnormal')
ok(
  '超时后三键仍可',
  imStore.canMatterCardActions(chase, imStore.liveTaskCard(chase)),
)
ok(
  '档案有未定责超时',
  imStore.archives.value.some(
    (a) => a.matterId === 'tk-wh-s4-b' && a.action === '超时异常' && /未定责/.test(a.result),
  ),
)

imStore.selectConv(chase.id)
imStore.openRewritePreview()
ok('超时态可打开回写', !!imStore.rewritePreview.value)
ok(
  '回写默认责任归属',
  /责任归属|认责/.test(imStore.rewritePreview.value?.conclusion ?? ''),
)
imStore.confirmRewrite()
ok('路径 B 回写进入冷静期', chase.lifecycle === 'settling')
ok('路径 B 工作记录 done', v2Store.tasks.value.find((t) => t.id === 'tk-wh-s4-b')?.status === 'done')

// 动态 trace
const mid = `tk-s4-dyn-${Date.now()}`
v2Store.tasks.value.push({
  id: mid,
  title: '领料断链 · 动态追责',
  intent: 'S4',
  status: 'waiting_user',
  initiator: '张仓管',
  assigneeRole: 'warehouse',
  dept: '仓储中心',
  sessionId: 'th-wh-trace',
  evidence: '动态',
  updatedAt: Date.now(),
})
imStore.meId.value = 'c-zhang'
const nid = imStore.startFromSuggest(
  {
    matterId: mid,
    matterTitle: '领料断链 · 动态追责',
    diagnosis: '动态 trace',
    question: '@王班长 @张仓管？',
    stakeholderIds: ['c-wang', 'c-zhang'],
    preferredKind: 'group',
    scene: 'trace',
    actionMode: 'create',
    groupTitle: '动态追责 · AI推动',
    sides: [
      { label: '车间主张 · ', claim: '已领' },
      { label: '仓储主张 · ', claim: '未出' },
    ],
  },
  'warehouse',
)
const dyn = imStore.conversations.value.find((c) => c.id === nid)
ok('动态 trace 创建推动群', !!dyn)
ok('动态 trace 无异常卡', !imStore.findAndon(dyn))
ok('动态 trace 有主持催办', (dyn?.messages ?? []).some((m) => /主持催办/.test(m.text ?? '')))
ok(
  '动态事项类型直查直追',
  imStore.matterCases.value.find((c) => c.matterId === mid)?.caseType === '直查直追',
)

console.log('')
if (fails.length) {
  console.log('FAIL · S4 直查直追')
  fails.forEach((f) => console.log('  -', f))
  process.exit(1)
}
console.log('PASS · S4 直查直追 Mock 闭环')
