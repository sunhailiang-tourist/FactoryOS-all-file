/**
 * 工作记录加号 · 业务闭环运行时自测（vite-node）
 * 用法：cd product-flow-studio && npx vite-node scripts/im-work-record-loop.mjs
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

console.log('Buddy v2 · 工作记录加号闭环\n')

// 默认岗位包 warehouse · 企业账号
ok('企业可见工作记录', v2Store.canSeeObserve.value === true)
ok(
  '可选记录非空且含 A-17',
  v2Store.pickableWorkRecords.value.some((t) => t.id === 'tk-wh-01'),
)
ok(
  '未完成优先（首条非 done/cancelled）',
  !['done', 'cancelled'].includes(v2Store.pickableWorkRecords.value[0]?.status),
)

const dmId = imStore.conversations.value.find((c) => c.kind === 'dm')?.id
ok('存在单聊会话', !!dmId, 'seed 缺 dm')
if (dmId) {
  imStore.selectConv(dmId)
  const before = imStore.activeConv.value?.messages.length ?? 0
  v2Store.sendWorkRecordFromAttach('tk-wh-01')
  const after = imStore.activeConv.value?.messages ?? []
  const card = after[after.length - 1]
  ok('IM 发工作记录卡', after.length === before + 1 && card?.kind === 'task_card')
  ok('任务卡绑 matterId', card?.matterId === 'tk-wh-01')
  ok('不自动建群（仍在原会话）', imStore.activeConvId.value === dmId)
}

const threadBefore = v2Store.activeThread.value?.messages.length ?? 0
v2Store.bringWorkRecordToAssistant('tk-wh-01')
const msgs = v2Store.activeThread.value?.messages ?? []
ok('助理拉起写入用户+助手消息', msgs.length >= threadBefore + 2)
const last = msgs[msgs.length - 1]
ok('叙事含起因过程当事人', /【起因】/.test(last?.text || '') && /【过程】/.test(last?.text || ''))
ok('无群时建议建群 CTA', last?.collabSuggest?.actionMode === 'create')
ok('建群建议绑 A-17', last?.collabSuggest?.matterId === 'tk-wh-01')

v2Store.actOnCollabSuggest(last.collabSuggest)
ok('点接受进入 IM', v2Store.sideNavKey.value === 'im')
ok('点接受后打开 A-17 新群', imStore.activeConv.value?.matterId === 'tk-wh-01')

// RMA：超时异常群仍在 → 建议回群（不自动建群）
v2Store.setSideNav('assistant')
v2Store.setJob('warehouse')
v2Store.bringWorkRecordToAssistant('tk-wh-04')
const last3 = v2Store.activeThread.value?.messages.at(-1)
ok(
  'RMA 超时群建议回群',
  last3?.collabSuggest?.actionMode === 'return' &&
    last3?.collabSuggest?.returnConvId === 'im-g-rma-timeout',
)

// 新建协同：用无群的 waiting_approval 财务单（切岗）
v2Store.setJob('finance')
ok(
  '财务岗可选报销单',
  v2Store.pickableWorkRecords.value.some((t) => t.id === 'tk-fin-02'),
)
v2Store.bringWorkRecordToAssistant('tk-fin-02')
const finHasGroup = v2Store.activeThread.value?.messages.at(-1)
ok(
  '报销单无群则建议建群',
  finHasGroup?.collabSuggest?.actionMode === 'create' &&
    finHasGroup?.collabSuggest?.matterId === 'tk-fin-02',
)

v2Store.bringWorkRecordToAssistant('tk-fin-04')
const finMsg = v2Store.activeThread.value?.messages.at(-1)
ok('无群事项建议发起协同', finMsg?.collabSuggest?.actionMode === 'create')
const convCountBefore = imStore.conversations.value.length
v2Store.actOnCollabSuggest(finMsg.collabSuggest)
ok('点发起后才建群', imStore.conversations.value.length === convCountBefore + 1)
ok(
  '新建群绑 matter',
  imStore.activeConv.value?.matterId === 'tk-fin-04' &&
    imStore.activeConv.value?.category === 'ai_push',
)

console.log('')
if (fails.length) {
  console.error(`FAIL · ${fails.length} 项未通过\n` + fails.map((f) => `  - ${f}`).join('\n'))
  process.exit(1)
}
console.log('PASS · 工作记录加号业务闭环全部通过')
