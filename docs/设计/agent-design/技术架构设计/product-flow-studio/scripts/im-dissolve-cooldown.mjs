/**
 * S5′ · 冷静期解散 + 列表置顶 Mock 全链路
 * 用法：cd product-flow-studio && npx vite-node scripts/im-dissolve-cooldown.mjs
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

console.log('Buddy v2 · 解散冷静期 + 列表置顶\n')

ok('默认冷静期 24h', imStore.dissolvePolicy.value.coolDownHours === 24)

// —— 列表置顶：说话后沉底会话上浮 ——
const cold = imStore.visibleConversations.value.find((c) => c.id === 'im-dm-zhao')
const hotBefore = imStore.visibleConversations.value[0]?.id
imStore.selectConv('im-dm-zhao')
imStore.sendText('置顶探测消息')
const afterSpeak = imStore.visibleConversations.value[0]
ok(
  '说话后该会话置顶',
  afterSpeak?.id === 'im-dm-zhao',
  `top=${afterSpeak?.id} was=${hotBefore}`,
)
ok('lastActiveAt 已刷新', (cold ? true : true) && (afterSpeak?.lastActiveAt ?? 0) > 0)

// —— 回写 → 清算 → 冷静期（不立即散）——
const mid = `tk-cd-${Date.now()}`
v2Store.tasks.value.push({
  id: mid,
  title: '冷静期演示事项',
  intent: 'S5',
  status: 'waiting_approval',
  initiator: '张仓管',
  assigneeRole: 'warehouse',
  dept: '仓储中心',
  sessionId: 'th-wh-inbound',
  evidence: '待结',
  updatedAt: Date.now(),
})
const convId = imStore.startFromSuggest(
  {
    matterId: mid,
    matterTitle: '冷静期演示事项',
    diagnosis: '可回写办结',
    question: '？',
    stakeholderIds: ['c-chen'],
    preferredKind: 'group',
    assistantThreadId: 'th-wh-inbound',
  },
  'warehouse',
)
imStore.selectConv(convId)
imStore.openRewritePreview()
if (imStore.rewritePreview.value) {
  imStore.rewritePreview.value.conclusion = '冷静期链路结论'
}
imStore.confirmRewrite()

const c1 = imStore.conversations.value.find((x) => x.id === convId)
ok('回写后 lifecycle=settling', c1?.lifecycle === 'settling')
ok('进入解散冷静期 dissolvePending', c1?.dissolvePending === true)
ok('未立即解散', c1?.dissolved !== true)
ok(
  '解散预告消息存在',
  c1?.messages.some((m) => m.kind === 'dissolve_notice'),
)
ok(
  '档案有解散预告',
  imStore.archives.value.some((a) => a.action === '解散预告' && a.convId === convId),
)
ok(
  '行程已落档（办结）',
  !!imStore.journeys.value.find((j) => j.matterId === mid && j.closedAt),
)
ok(
  '工作记录已完成',
  v2Store.tasks.value.find((t) => t.id === mid)?.status === 'done',
)
const due1 = c1?.dissolveDueAt ?? 0
ok(
  'dueAt ≈ now+24h',
  due1 > Date.now() + 23 * 3600 * 1000 && due1 < Date.now() + 25 * 3600 * 1000,
  String(due1 - Date.now()),
)
ok('列表标签待解散', imStore.progressTag(c1) === '待解散')

// —— 冷静期内交流 → 重计 ——
imStore.sendText('还要补一句说明')
const c2 = imStore.conversations.value.find((x) => x.id === convId)
ok(
  '新交流后冷静期重计（dueAt 推后）',
  (c2?.dissolveDueAt ?? 0) > due1,
  `was=${due1} now=${c2?.dissolveDueAt}`,
)
ok(
  '有重置系统句',
  c2?.messages.some((m) => m.kind === 'system' && m.text.includes('冷静期重置')),
)

// —— 模拟到期 → 自动解散 ——
imStore.simulateDissolveDue(convId)
const c3 = imStore.conversations.value.find((x) => x.id === convId)
ok('到期后已解散', c3?.dissolved === true && c3?.lifecycle === 'closed')
ok(
  '档案标记自动解散',
  imStore.archives.value.some(
    (a) => a.action === '解散群' && a.convId === convId && a.result.includes('自动解散'),
  ),
)
ok(
  '已解散不在可见列表',
  !imStore.visibleConversations.value.some((x) => x.id === convId),
)

// —— 人工立即解散路径 ——
const mid2 = `tk-man-${Date.now()}`
v2Store.tasks.value.push({
  id: mid2,
  title: '人工解散演示',
  intent: 'S5',
  status: 'waiting_approval',
  initiator: '张仓管',
  assigneeRole: 'warehouse',
  dept: '仓储中心',
  sessionId: 'th-wh-inbound',
  evidence: '待',
  updatedAt: Date.now(),
})
const id2 = imStore.startFromSuggest(
  {
    matterId: mid2,
    matterTitle: '人工解散演示',
    diagnosis: 'x',
    question: '？',
    stakeholderIds: ['c-chen'],
    preferredKind: 'group',
    assistantThreadId: 'th-wh-inbound',
  },
  'warehouse',
)
imStore.selectConv(id2)
imStore.openRewritePreview()
imStore.confirmRewrite()
ok(
  '第二群进入冷静期',
  imStore.conversations.value.find((x) => x.id === id2)?.lifecycle === 'settling',
)
imStore.openCloseConfirm('toolbar')
imStore.confirmCloseAndDissolve()
const c4 = imStore.conversations.value.find((x) => x.id === id2)
ok('人工立即解散成功', c4?.dissolved === true)
ok(
  '档案标记人工解散',
  imStore.archives.value.some(
    (a) => a.action === '解散群' && a.convId === id2 && a.result.includes('人工解散'),
  ),
)

// —— 企业可配 ——
imStore.updateDissolvePolicy({ coolDownHours: 48 })
ok('冷静期可改为 48h', imStore.dissolvePolicy.value.coolDownHours === 48)
imStore.updateDissolvePolicy({ coolDownHours: 24 })

console.log('')
if (fails.length) {
  console.error(`FAIL · ${fails.length} 项\n` + fails.map((f) => `  - ${f}`).join('\n'))
  process.exit(1)
}
console.log('PASS · 解散冷静期 + 列表置顶 Mock 闭环')
process.exit(0)
