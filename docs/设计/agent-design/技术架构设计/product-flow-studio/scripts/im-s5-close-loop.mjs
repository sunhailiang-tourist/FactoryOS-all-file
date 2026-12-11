/**
 * S5 · 必须先回写进入冷静期，再自动到期或顶栏立即解散。
 * 未回写点「办结归档」不会打开散群确认。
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

console.log('Buddy v2 · S5 回写清算 → 冷静期解散\n')

const suggest = {
  matterId: `tk-s5-${Date.now()}`,
  matterTitle: 'S5 事结演示入库单',
  diagnosis: 'S5 自测',
  question: '？',
  stakeholderIds: ['c-chen'],
  preferredKind: 'group',
  crossDomainWarn: false,
  assistantThreadId: 'th-wh-inbound',
}
v2Store.tasks.value.push({
  id: suggest.matterId,
  title: suggest.matterTitle,
  intent: 'S5',
  status: 'waiting_approval',
  initiator: '张仓管',
  assigneeRole: 'warehouse',
  dept: '仓储中心',
  sessionId: 'th-wh-inbound',
  evidence: '待主管确认过账',
  updatedAt: Date.now(),
})
const convId = imStore.startFromSuggest(suggest, 'warehouse')
imStore.selectConv(convId)
ok('创建 AI 推动群', !!convId)

imStore.openRewritePreview()
ok('打开回写确认层', !!imStore.rewritePreview.value)
if (imStore.rewritePreview.value) {
  imStore.rewritePreview.value.conclusion = '陈主管已确认过账'
}
imStore.confirmRewrite()
ok('确认后关闭回写层', !imStore.rewritePreview.value)

const conv = imStore.conversations.value.find((c) => c.id === convId)
ok('进入 settling 冷静期', conv?.lifecycle === 'settling' && conv?.dissolvePending)
ok('未立即解散', !conv?.dissolved)
ok(
  '解散预告卡',
  conv?.messages.some((m) => m.kind === 'dissolve_notice'),
)
ok(
  '工作记录已完成',
  v2Store.tasks.value.find((t) => t.id === suggest.matterId)?.status === 'done',
)

imStore.simulateDissolveDue(convId)
const after = imStore.conversations.value.find((c) => c.id === convId)
ok('模拟到期后自动解散', after?.dissolved === true)
ok(
  '档案自动解散',
  imStore.archives.value.some(
    (a) => a.convId === convId && a.action === '解散群' && a.result.includes('自动解散'),
  ),
)

// 回写进入冷静期后，顶栏「立即解散」
const mid2 = `tk-s5-tb-${Date.now()}`
v2Store.tasks.value.push({
  id: mid2,
  title: 'S5 顶栏人工解散',
  intent: 'S5',
  status: 'waiting_approval',
  initiator: '张仓管',
  assigneeRole: 'warehouse',
  dept: '仓储中心',
  sessionId: 'th-wh-inbound',
  evidence: '待签',
  updatedAt: Date.now(),
})
const id2 = imStore.startFromSuggest(
  {
    matterId: mid2,
    matterTitle: 'S5 顶栏人工解散',
    diagnosis: '顶栏',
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
imStore.recordAction('归档')
ok('顶栏立即解散 → 打开确认层', !!imStore.closeConfirm.value)
imStore.confirmCloseAndDissolve()
ok(
  '人工解散',
  imStore.conversations.value.find((c) => c.id === id2)?.dissolved === true &&
    imStore.archives.value.some(
      (a) => a.convId === id2 && a.action === '解散群' && a.result.includes('人工解散'),
    ),
)

console.log('')
if (fails.length) {
  console.error(`FAIL · ${fails.length} 项\n` + fails.map((f) => `  - ${f}`).join('\n'))
  process.exit(1)
}
console.log('PASS · S5 冷静期解散 Mock 闭环')
process.exit(0)
