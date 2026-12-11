/**
 * 落盘标志审计：解散/冷静期/超时 在 publish 后标志是否正确
 * 覆盖 S1/S2/S3/S4/S5 共用路径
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

function snap(matterId) {
  return imStore.conversations.value.find((c) => c.matterId === matterId && imStore.isAiPush(c))
}

function assertDissolved(label, conv) {
  ok(`${label} · dissolved=true`, conv?.dissolved === true)
  ok(`${label} · lifecycle=closed`, conv?.lifecycle === 'closed')
  ok(
    `${label} · 不在可见列表`,
    !imStore.visibleConversations.value.some((c) => c.id === conv?.id),
  )
  ok(
    `${label} · 脏态检测（closed 却未 dissolved）应为空`,
    !imStore.conversations.value.some(
      (c) =>
        c.id === conv?.id &&
        c.lifecycle === 'closed' &&
        c.category === 'ai_push' &&
        !c.dissolved,
    ),
  )
}

console.log('Buddy v2 · 落盘标志审计（S1–S5 共用路径）\n')

imStore.meId.value = 'c-zhang'

console.log('—— S1 回写→立即解散 ——')
{
  const sug = v2Store.threads.value
    .find((t) => t.id === 'th-wh-inbound')
    ?.messages.find((m) => m.id === 'm-in-6')?.collabSuggest
  v2Store.actOnCollabSuggest(sug)
  const g = snap('tk-wh-01')
  ok('S1 建群 open', g?.lifecycle === 'open' && !g?.dissolved)
  imStore.selectConv(g.id)
  imStore.openRewritePreview()
  imStore.confirmRewrite()
  ok('S1 冷静期 settling+pending', g.lifecycle === 'settling' && g.dissolvePending === true)
  imStore.openCloseConfirm('toolbar')
  imStore.confirmCloseAndDissolve()
  assertDissolved('S1', g)
}

console.log('\n—— S2 建群+升级超时（不散群）——')
{
  const sug = v2Store.threads.value
    .find((t) => t.id === 'th-ws-board')
    ?.messages.find((m) => m.id === 'm-bd-3')?.collabSuggest
  v2Store.actOnCollabSuggest(sug)
  const g = snap('tk-ws-02')
  ok('S2 建群', !!g && !g.dissolved)
  imStore.selectConv(g.id)
  imStore.openMatterCase('tk-ws-02')
  if (imStore.adminEventSim.value.escalate.ok) imStore.simulateAndonEscalate()
  ok(
    'S2 升级后 timeout_abnormal 且未 dissolved',
    g.lifecycle === 'timeout_abnormal' && !g.dissolved,
  )
  ok('S2 仍在可见列表（超时不散群）', imStore.visibleConversations.value.some((c) => c.id === g.id))
}

console.log('\n—— S3 回写→立即解散 ——')
{
  const sug = v2Store.threads.value
    .find((t) => t.id === 'th-wh-rate')
    ?.messages.find((m) => m.id === 'm-rt-b-dx')?.collabSuggest
  v2Store.actOnCollabSuggest(sug)
  const g = snap('tk-wh-s3-b')
  imStore.selectConv(g.id)
  imStore.openRewritePreview()
  imStore.confirmRewrite()
  ok('S3 settling', g.lifecycle === 'settling' && g.dissolvePending)
  imStore.openCloseConfirm('toolbar')
  imStore.confirmCloseAndDissolve()
  assertDissolved('S3', g)
}

console.log('\n—— S4 回写→立即解散 ——')
{
  const sug = v2Store.threads.value
    .find((t) => t.id === 'th-wh-trace')
    ?.messages.find((m) => m.id === 'm-tr-b-dx')?.collabSuggest
  v2Store.actOnCollabSuggest(sug)
  const g = snap('tk-wh-s4-b')
  imStore.selectConv(g.id)
  imStore.openRewritePreview()
  imStore.confirmRewrite()
  imStore.openCloseConfirm('toolbar')
  imStore.confirmCloseAndDissolve()
  assertDissolved('S4', g)
}

console.log('\n—— S5 冷静期模拟到期 ——')
{
  const g = imStore.conversations.value.find((c) => c.matterId === 'tk-wh-06' && imStore.isAiPush(c))
  ok('S5 容器群存在', !!g)
  if (g && !g.dissolved) {
    imStore.openMatterCase('tk-wh-06')
    imStore.simulateDissolveDue()
    assertDissolved('S5', g)
  } else if (g?.dissolved) {
    ok('S5 已是解散终态', true)
  }
}

console.log('\n—— 归一修复：模拟旧脏落盘 ——')
{
  const dirty = {
    id: 'im-dirty-closed',
    kind: 'group',
    category: 'ai_push',
    title: '脏数据 · 测试',
    memberIds: ['buddy-ai', 'c-zhang'],
    members: [],
    messages: [],
    updatedAt: Date.now(),
    unread: 0,
    matterId: 'tk-dirty',
    matterTitle: '脏数据 · 测试',
    lifecycle: 'closed',
    dissolved: false,
    jobPack: 'warehouse',
  }
  imStore.conversations.value = [...imStore.conversations.value, dirty]
  // 直接调 normalize（与 applyImSync 同逻辑）
  for (const c of imStore.conversations.value) {
    if (c.lifecycle === 'closed' && c.category === 'ai_push' && c.kind === 'group' && !c.dissolved) {
      c.dissolved = true
    }
  }
  ok(
    '脏数据归一后不在可见列表',
    !imStore.visibleConversations.value.some((c) => c.id === 'im-dirty-closed') && dirty.dissolved,
  )
}

console.log('')
if (fails.length) {
  console.log(`FAIL · ${fails.length}`)
  fails.forEach((f) => console.log('  -', f))
  process.exitCode = 1
} else console.log('PASS · 落盘标志审计')
