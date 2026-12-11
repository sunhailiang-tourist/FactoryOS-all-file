/**
 * S1 · 卡点自动协同 Mock 闭环自测
 * 用法：cd product-flow-studio && npx vite-node scripts/im-s1-collab-loop.mjs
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

console.log('Buddy v2 · S1 卡点自动协同闭环\n')

ok('S1 种子未预建 A-17 群', !imStore.findExistingByMatter('tk-wh-01'))
const dxA17 = v2Store.threads.value.find((th) => th.id === 'th-wh-inbound')?.messages.find((m) => m.id === 'm-in-6')
ok('S1 诊断卡为建群建议', dxA17?.collabSuggest?.actionMode === 'create' && !dxA17.collabSuggest.returnConvId)
imStore.meId.value = 'c-zhang'
v2Store.actOnCollabSuggest(dxA17.collabSuggest)
const a17 = imStore.findExistingByMatter('tk-wh-01')
ok('接受建议后才有 A-17 推动群', !!a17 && imStore.isAiPush(a17))
ok(
  'S1 回助理应变回群',
  imStore.resolveCollabSuggest(dxA17.collabSuggest).actionMode === 'return' &&
    imStore.resolveCollabSuggest(dxA17.collabSuggest).ctaLabel !== '接受建议并建群',
)
ok(
  'S1 治理已出现 A-17 群事件',
  imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-01')?.convId === a17.id,
)
ok(
  'S1 工作记录名=群名',
  v2Store.tasks.value.find((t) => t.id === 'tk-wh-01')?.title === a17.title &&
    a17.matterTitle === a17.title,
)
ok('A-17 为 AI 推动', imStore.isAiPush(a17))
ok('A-17 有时间线且含诊/建通道', (() => {
  const kinds = (a17?.timeline ?? []).map((t) => t.kind)
  return kinds.includes('diagnose') && kinds.includes('open_collab')
})())
const seedCard = a17?.messages.find((m) => m.kind === 'task_card' && m.matterId === 'tk-wh-01')
ok('A-17 有事项任务卡', !!seedCard)
imStore.selectConv(a17.id)
ok(
  '卡上三键可对 A-17 任务卡展示',
  imStore.canMatterCardActions(imStore.activeConv.value, seedCard),
)
imStore.recordAction('归档')
ok(
  'A-17 未回写顶栏不能散群',
  !imStore.closeConfirm.value &&
    imStore.activeConv.value?.lifecycle === 'open' &&
    !imStore.activeConv.value?.dissolved,
)

const tlBefore = imStore.activeConv.value?.timeline?.length ?? 0
const nudgeArBefore = imStore.archives.value.filter(
  (a) => a.action === '催办' && a.convId === a17.id,
).length

imStore.recordAction('催办')
ok(
  '催办写入时间线 nudge',
  (imStore.activeConv.value?.timeline?.length ?? 0) === tlBefore + 1 &&
    imStore.activeConv.value?.timeline?.at(-1)?.kind === 'nudge',
)
const nudgeArAfter = imStore.archives.value.filter(
  (a) => a.action === '催办' && a.convId === a17.id,
).length
ok('催办写入档案', nudgeArAfter === nudgeArBefore + 1)

const tl2 = imStore.activeConv.value?.timeline?.length ?? 0
imStore.recordAction('补材料')
ok(
  '补材料写入时间线 evidence',
  (imStore.activeConv.value?.timeline?.length ?? 0) === tl2 + 1 &&
    imStore.activeConv.value?.timeline?.at(-1)?.kind === 'evidence',
)
ok(
  '补材料产生文件消息',
  imStore.activeConv.value?.messages.some((m) => m.kind === 'file' && m.text?.includes('补传')),
)

const tl3 = imStore.activeConv.value?.timeline?.length ?? 0
imStore.openRewritePreview()
ok('回写打开确认层', !!imStore.rewritePreview.value)
imStore.confirmRewrite()
const kinds = (imStore.activeConv.value?.timeline ?? []).map((t) => t.kind)
ok(
  '确认回写写入时间线 rewrite（并清算 close）',
  (imStore.activeConv.value?.timeline?.length ?? 0) >= tl3 + 1 &&
    kinds.includes('rewrite') &&
    kinds.includes('close'),
)
ok(
  '确认回写后出现建议办结卡或解散预告',
  imStore.activeConv.value?.messages.some(
    (m) => m.kind === 'close_suggest' || m.kind === 'dissolve_notice',
  ),
)

// —— 新建协同：从 suggest 建群带任务卡+时间线 ——
const suggest = {
  matterId: `tk-s1-demo-${Date.now()}`,
  matterTitle: 'S1 卡点演示入库单',
  diagnosis: '审批卡点成立：待陈主管签批超过 SLA。',
  question: '@陈主管 预计何时完成审批？',
  stakeholderIds: ['c-chen'],
  preferredKind: 'group',
  crossDomainWarn: false,
  assistantThreadId: 'th-wh-inbound',
  ctaLabel: '建议发起事项协同',
}
const newId = imStore.startFromSuggest(suggest, 'warehouse')
const neu = imStore.conversations.value.find((c) => c.id === newId)
ok('startFromSuggest 创建 AI 推动群', !!neu && imStore.isAiPush(neu))
ok('新建群含 ai_open', neu?.messages.some((m) => m.kind === 'ai_open'))
ok('新建群含 task_card', neu?.messages.some((m) => m.kind === 'task_card'))
ok(
  '新建群时间线含诊+建通道',
  (() => {
    const kinds = (neu?.timeline ?? []).map((t) => t.kind)
    return kinds.includes('diagnose') && kinds.includes('open_collab')
  })(),
)
const neuCard = neu?.messages.find((m) => m.kind === 'task_card')
ok('新建群任务卡可出三键', imStore.canMatterCardActions(neu, neuCard))

const kwId = `tk-s1-kw-${Date.now()}`
v2Store.tasks.value.push({
  id: kwId,
  title: '入库缺料待签批',
  intent: 'S1',
  status: 'waiting_approval',
  initiator: '张仓管',
  assigneeRole: 'warehouse',
  dept: '仓储中心',
  sessionId: 'th-wh-inbound',
  evidence: '关键字对照',
  updatedAt: Date.now(),
})
const kwConv = imStore.startFromSuggest(
  {
    matterId: kwId,
    matterTitle: '入库缺料待签批',
    diagnosis: '线体缺料 Andon 文案但未声明 scene',
    question: '@陈主管 何时过账？',
    stakeholderIds: ['c-chen'],
    preferredKind: 'group',
    assistantThreadId: 'th-wh-inbound',
  },
  'warehouse',
)
ok(
  '无 scene=andon 不发异常卡',
  !imStore.conversations.value.find((c) => c.id === kwConv)?.messages.some((m) => m.kind === 'andon_card'),
)

// 普通群不得出卡上三键
const normal = imStore.conversations.value.find((c) => c.category === 'normal_group')
if (normal) {
  imStore.selectConv(normal.id)
  const anyCard = {
    id: 'x',
    convId: normal.id,
    kind: 'task_card',
    fromId: 'c-zhang',
    text: 'x',
    at: Date.now(),
    matterId: normal.matterId || 'tk-x',
  }
  ok('普通群不出卡上三键', !imStore.canMatterCardActions(normal, anyCard))
}

ok('企业账号可看观测（档案/治理侧）', v2Store.canSeeObserve.value === true)

console.log('')
if (fails.length) {
  console.error(`FAIL · ${fails.length} 项\n` + fails.map((f) => `  - ${f}`).join('\n'))
  process.exit(1)
}
console.log('PASS · S1 卡点自动协同 Mock 闭环')
process.exit(0)
