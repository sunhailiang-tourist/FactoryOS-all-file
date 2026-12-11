/**
 * S4 精细化验收：种子厚度/卫生 + 双路径闭环 + 治理 + 与 S1/S2/S3 隔离
 * 用法：cd product-flow-studio && ./node_modules/.bin/vite-node scripts/im-s4-deep-audit.mjs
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

console.log('Buddy v2 · S4 精细化验收\n')
console.log('—— A · 种子卫生与厚度 ——\n')

const th = v2Store.threads.value.find((t) => t.id === 'th-wh-trace')
const taskA = v2Store.tasks.value.find((t) => t.id === 'tk-wh-s4-a')
const taskB = v2Store.tasks.value.find((t) => t.id === 'tk-wh-s4-b')
const jyA = imStore.journeys.value.find((j) => j.matterId === 'tk-wh-s4-a')
const jyB = imStore.journeys.value.find((j) => j.matterId === 'tk-wh-s4-b')
const archA = imStore.archives.value.filter((a) => a.matterId === 'tk-wh-s4-a')
const archB = imStore.archives.value.filter((a) => a.matterId === 'tk-wh-s4-b')

ok('助理线程存在', !!th && th.jobPack === 'warehouse' && th.title === '批次 · 直查直追')
ok('线程含引导 + A入诊/诊断 + B入诊/诊断', th?.messages?.length >= 5)
const ids = th?.messages.map((m) => m.id) ?? []
ok('消息 id 不重复', new Set(ids).size === ids.length)
ok(
  '消息时间不倒流',
  th?.messages.every((m, i, arr) => i === 0 || m.at + 1 >= arr[i - 1].at),
)
ok('A 入诊含箱标图', th?.messages.find((m) => m.id === 'm-tr-a-cap')?.modality === 'image')
ok(
  'A 诊断为查结卡无 CTA',
  /【查结 · 不建群】/.test(th?.messages.find((m) => m.id === 'm-tr-a-dx')?.text ?? '') &&
    !th?.messages.find((m) => m.id === 'm-tr-a-dx')?.collabSuggest,
)
ok(
  'A 查结卡含经手链字段',
  /批次|经手|当前态|判定|工作记录|协同/.test(
    th?.messages.find((m) => m.id === 'm-tr-a-dx')?.text ?? '',
  ),
)
const sug = th?.messages.find((m) => m.id === 'm-tr-b-dx')?.collabSuggest
ok('B 诊断含追责建议', sug?.scene === 'trace' && sug?.actionMode === 'create')
ok('B CTA 接受建议并追责', sug?.ctaLabel === '接受建议并追责')
ok('B 不预建群', !sug?.returnConvId && !imStore.findExistingByMatter('tk-wh-s4-b'))
ok(
  'B 锁人=王班长+张仓管（非质检）',
  sug?.stakeholderIds?.includes('c-wang') &&
    sug?.stakeholderIds?.includes('c-zhang') &&
    !sug?.stakeholderIds?.includes('c-zhao'),
)
ok('B 有两造 sides', (sug?.sides?.length ?? 0) >= 2)
ok(
  'B 定位串完整',
  /#m-tr-b-cap/.test(sug?.originLocator ?? '') &&
    /tk-wh-s4-b/.test(sug?.originLocator ?? '') &&
    sug?.originCaptureMsgId === 'm-tr-b-cap' &&
    sug?.originAssistantMsgId === 'm-tr-b-dx',
)
ok('B 跨域告警', sug?.crossDomainWarn === true)
ok('引导文案声明勿与完成率/A-17 混淆', /完成率|A-17/.test(th?.messages.find((m) => m.id === 'm-tr-hi')?.text ?? ''))

ok('工作记录 A done + session 对齐', taskA?.status === 'done' && taskA?.sessionId === 'th-wh-trace')
ok('工作记录 B waiting + session 对齐', taskB?.status === 'waiting_user' && taskB?.sessionId === 'th-wh-trace')
ok('A storyBrief 齐全', !!(taskA?.storyBrief?.origin && taskA.storyBrief.process?.length && taskA.storyBrief.outcome))
ok('B storyBrief 齐全', !!(taskB?.storyBrief?.origin && taskB.storyBrief.process?.length && taskB.storyBrief.outcome))
ok('A 有 resultRefs', (taskA?.resultRefs?.length ?? 0) >= 1)
ok('A 证据含库位', /Q-良品|库位/.test(taskA?.evidence ?? ''))
ok('B 证据含 MES/WMS', /MES|WMS/.test(taskB?.evidence ?? ''))

ok('行程 A 已关闭无群', !!jyA?.closedAt && !jyA?.convId)
ok('行程 A 助理线程', jyA?.assistantThreadId === 'th-wh-trace')
ok('行程 A processBrief 含入诊锚点', /#m-tr-a-cap/.test(jyA?.processBrief ?? ''))
ok('行程 B 进行中待建群', !jyB?.closedAt && /尚未建群/.test(jyB?.conclusion ?? ''))
ok('行程 B 卡点含待定责', jyB?.bottleneckTags?.includes('待定责'))

ok('档案 A 有结论回写+办结', archA.some((a) => a.action === '结论回写') && archA.some((a) => a.action === '办结'))
ok('档案 A channel=assistant', archA.every((a) => a.channel === 'assistant'))
ok('档案 A 无建群', !archA.some((a) => a.action === '建群'))
ok('档案 B 种子无建群动作（待运行时）', archB.length === 0 || !archB.some((a) => a.action === '建群'))

const caseA = imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s4-a')
const caseB = imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s4-b')
ok('治理 A 类型直查直追·已办结·无群', caseA?.caseType === '直查直追' && caseA?.status === '已办结' && !caseA?.convId)
ok('治理 B 类型直查直追·进行中', caseB?.caseType === '直查直追' && caseB?.status === '进行中')
ok('治理 A 回填助理线程', caseA?.assistantThreadId === 'th-wh-trace')

console.log('\n—— B · 隔离：不得污染 S1/S2/S3 ——\n')

ok(
  '入库助理无 S4 事项消息',
  !v2Store.threads.value
    .find((t) => t.id === 'th-wh-inbound')
    ?.messages.some((m) => /L-8821|M-4410|领料断链|直查直追/.test(m.text ?? '')),
)
ok(
  '完成率助理无 S4 事项',
  !v2Store.threads.value
    .find((t) => t.id === 'th-wh-rate')
    ?.messages.some((m) => m.collabSuggest?.scene === 'trace' || /L-8821|领料断链/.test(m.text ?? '')),
)
ok(
  'S3-A 仍汇报质疑',
  imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s3-a')?.caseType === '汇报质疑',
)
ok(
  'S3-B 仍汇报质疑',
  imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s3-b')?.caseType === '汇报质疑',
)
ok(
  'B-09 仍挂入库助理（未被改成 S4）',
  v2Store.tasks.value.find((t) => t.id === 'tk-wh-08')?.sessionId === 'th-wh-inbound',
)
ok(
  '无预建领料断链 AI 推动群',
  !imStore.conversations.value.some(
    (c) => imStore.isAiPush(c) && /领料断链追责/.test(c.title) && c.matterId === 'tk-wh-s4-b',
  ),
)
ok(
  '标题含批次的直查不会吃掉 A-17 类型规则（白名单优先于批次）',
  caseA?.caseType === '直查直追',
)

console.log('\n—— C · 路径 B 运行时闭环（精细） ——\n')

imStore.meId.value = 'c-zhang'
v2Store.actOnCollabSuggest(sug)
const g = imStore.conversations.value.find((c) => c.matterId === 'tk-wh-s4-b' && imStore.isAiPush(c))
ok('建群成功 open', !!g && g.lifecycle === 'open' && g.flowScene === 'trace')
ok('群名对齐工作记录', g?.title === g?.matterTitle && /领料断链追责/.test(g?.title ?? ''))
ok(
  '成员含 AI+仓管+班长',
  g?.memberIds.includes('buddy-ai') &&
    g?.memberIds.includes('c-zhang') &&
    g?.memberIds.includes('c-wang'),
)
ok('无 andon_card', !(g?.messages ?? []).some((m) => m.kind === 'andon_card'))
ok('有 ai_open', (g?.messages ?? []).some((m) => m.kind === 'ai_open'))
ok('开场写明不定责', /不定责|不改库存/.test(g?.messages.find((m) => m.kind === 'ai_open')?.text ?? ''))
ok('有分歧拆分', (g?.messages ?? []).some((m) => /分歧拆分/.test(m.text ?? '')))
ok('有主持催办', (g?.messages ?? []).some((m) => /主持催办/.test(m.text ?? '')))
ok('催办文案不含「已定责」', !(g?.messages ?? []).some((m) => /已定责/.test(m.text ?? '')))
const live = imStore.liveTaskCard(g)
ok('任务卡待定责', /待定责/.test(live?.matterStatus ?? ''))
ok('三键可用', imStore.canMatterCardActions(g, live))
ok(
  '时间线含诊+建通道+催办',
  (g?.timeline ?? []).some((e) => e.kind === 'diagnose') &&
    (g?.timeline ?? []).some((e) => e.kind === 'open_collab') &&
    (g?.timeline ?? []).some((e) => e.kind === 'nudge'),
)
ok(
  '档案建群+催办',
  imStore.archives.value.some((a) => a.matterId === 'tk-wh-s4-b' && a.action === '建群') &&
    imStore.archives.value.some(
      (a) => a.matterId === 'tk-wh-s4-b' && a.action === '催办' && /不代定责/.test(a.result),
    ),
)
ok(
  '回助理 CTA=回到追责协同',
  imStore.resolveCollabSuggest(sug).actionMode === 'return' &&
    imStore.resolveCollabSuggest(sug).ctaLabel === '回到追责协同',
)

imStore.recordAction('催办')
ok(
  '人点再催写入档案',
  imStore.archives.value.filter((a) => a.matterId === 'tk-wh-s4-b' && a.action === '催办').length >= 2,
)

imStore.openMatterCase('tk-wh-s4-b')
const sim = imStore.adminEventSim.value
ok('治理 escalate 不可点', sim.escalate.ok === false)
ok('治理 reassign 不可点', sim.reassignTimeout.ok === false)
ok('治理 traceTimeout 可点', sim.traceTimeout.ok === true)
imStore.simulateTraceTimeout()
ok('超时 lifecycle', g.lifecycle === 'timeout_abnormal')
ok('超时后三键仍可', imStore.canMatterCardActions(g, imStore.liveTaskCard(g)))
ok(
  '超时档案含未定责',
  imStore.archives.value.some(
    (a) => a.matterId === 'tk-wh-s4-b' && a.action === '超时异常' && /未定责/.test(a.result),
  ),
)
ok(
  '治理列表状态超时异常',
  imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s4-b')?.status === '超时异常',
)
ok('未回写不能散', (() => {
  imStore.recordAction('归档')
  return !imStore.closeConfirm.value && g.lifecycle === 'timeout_abnormal'
})())

imStore.selectConv(g.id)
imStore.openRewritePreview()
ok('回写层打开', !!imStore.rewritePreview.value)
ok(
  '默认结论责任归属',
  /责任归属|认责/.test(imStore.rewritePreview.value?.conclusion ?? ''),
)
ok(
  '默认结论不是考核88%',
  !/88%|考核/.test(imStore.rewritePreview.value?.conclusion ?? ''),
)
imStore.confirmRewrite()
ok('进入 settling', g.lifecycle === 'settling')
ok('工作记录 done', v2Store.tasks.value.find((t) => t.id === 'tk-wh-s4-b')?.status === 'done')
ok('有解散预告', (g.messages ?? []).some((m) => m.kind === 'dissolve_notice'))
ok(
  '档案有结论回写',
  imStore.archives.value.some(
    (a) => a.matterId === 'tk-wh-s4-b' && a.action === '结论回写' && /责任|认责/.test(a.result),
  ),
)

imStore.openMatterCase('tk-wh-s4-b')
ok('冷静期可模拟到期', imStore.adminEventSim.value.dissolveDue.ok === true)
imStore.simulateDissolveDue()
ok('到期后已解散', g.dissolved === true || g.lifecycle === 'closed')

console.log('\n—— D · 制造业场景合理性抽检 ——\n')

ok('A 是查批次去向不是审批催签', /L-8821|库位|经手/.test(taskA?.evidence ?? ''))
ok('B 是账实断链不是完成率虚报', /MES|WMS|领料|在库/.test(taskB?.evidence ?? '') && !/完成率|96%/.test(taskB?.evidence ?? ''))
ok('B 涉事人跨车间仓储', sug?.stakeholderIds?.includes('c-wang'))
ok('AI 禁区与 S3 不同（不定责非代考核）', /不定责/.test(g?.messages.find((m) => /分歧拆分/.test(m.text ?? ''))?.text ?? ''))

console.log('')
if (fails.length) {
  console.log(`FAIL · S4 精细化验收 · ${fails.length} 项`)
  fails.forEach((f) => console.log('  -', f))
  process.exit(1)
}
console.log('PASS · S4 精细化验收（种子厚度 + 闭环 + 隔离）')
