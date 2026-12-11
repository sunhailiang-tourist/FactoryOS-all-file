/**
 * S1/S2/S5 多种子场景对账 · 不改功能，只验数据完整与可交互
 */
import { imStore } from '../src/buddy/versions/v2/mock/im/store.ts'
import { v2Store } from '../src/buddy/versions/v2/mock/store.ts'
import { SEED_THREADS } from '../src/buddy/versions/v2/mock/demo-threads.ts'
import { SEED_TASKS } from '../src/buddy/versions/v2/mock/tasks.ts'

const fails = []
function ok(name, cond, detail = '') {
  if (cond) console.log(`  ✓ ${name}`)
  else {
    fails.push(name + (detail ? ` · ${detail}` : ''))
    console.log(`  ✗ ${name}${detail ? ` · ${detail}` : ''}`)
  }
}

function conv(id) {
  return imStore.conversations.value.find((c) => c.id === id)
}

function archives(convId) {
  return imStore.archives.value.filter((a) => a.convId === convId)
}

function journey(convId) {
  return imStore.journeys.value.find((j) => j.convId === convId)
}

console.log('Buddy v2 · S1/S2/S5 多种子链路对账\n')

function dx(threadId, msgId) {
  return v2Store.threads.value.find((th) => th.id === threadId)?.messages.find((m) => m.id === msgId)
}
ok('S1 A-17 种子未预建群', !imStore.findExistingByMatter('tk-wh-01'))
ok('S1 A-17 诊断卡 create', dx('th-wh-inbound', 'm-in-6')?.collabSuggest?.actionMode === 'create')
ok('S1 紧急补料种子未预建群', !imStore.findExistingByMatter('tk-wh-05'))
ok('S1 紧急补料诊断卡 create', dx('th-wh-inbound', 'm-in-urgent')?.collabSuggest?.actionMode === 'create')
ok('S1 报销种子未预建群', !imStore.findExistingByMatter('tk-fin-02'))
ok('S1 报销诊断卡 create', dx('th-fin-expense', 'm-fn-2')?.collabSuggest?.actionMode === 'create')
ok('S2 二号线种子未预建群', !imStore.findExistingByMatter('tk-ws-02'))
ok('S2 二号线诊断卡 create', dx('th-ws-board', 'm-bd-3')?.collabSuggest?.actionMode === 'create')
ok('入库会话不含退货超时切片', !dx('th-wh-inbound', 'm-in-rma-dx'))
ok('看板会话不含四号线回群切片', !dx('th-ws-board', 'm-bd-l4-dx'))
ok('退货会话回群 CTA', dx('th-wh-rma', 'm-in-rma-dx')?.collabSuggest?.actionMode === 'return')
ok('容器会话回群 CTA', dx('th-wh-bin', 'm-in-bin-dx')?.collabSuggest?.actionMode === 'return')
ok('线体对照会话回群 CTA', dx('th-ws-andon', 'm-bd-l4-dx')?.collabSuggest?.actionMode === 'return')
ok('RMA 群绑退货助理', conv('im-g-rma-timeout')?.assistantThreadId === 'th-wh-rma')
ok('四号线群绑线体对照助理', conv('im-g-line4')?.assistantThreadId === 'th-ws-andon')
ok('容器群绑冷静期助理', conv('im-g-bin-cool')?.assistantThreadId === 'th-wh-bin')

const line4 = conv('im-g-line4')
ok('S2 四号线已认领未确认', line4?.messages.find((m) => m.kind === 'andon_card')?.andon?.ownerId === 'c-wang')
ok(
  'S2 四号线无确认时间',
  !line4?.messages.find((m) => m.kind === 'andon_card')?.andon?.confirmedAt,
)
ok('S2 四号线档案有认领', archives('im-g-line4').some((a) => a.action === '认领'))

const line5 = conv('im-g-line5')
const offer = line5?.messages.find((m) => m.kind === 'andon_offer')?.reassignOffer
ok('S2 五号线有接应卡', offer?.status === 'pending' && offer?.toId === 'c-liu')
ok('S2 五号线已拉刘仓管进群', line5?.memberIds.includes('c-liu') && offer?.pulledIn)
ok('S2 五号线转派仅 IM 触达', JSON.stringify(offer?.channels) === JSON.stringify(['im']))
ok(
  'S2 五号线责任仍是王班长',
  line5?.messages.find((m) => m.kind === 'andon_card')?.andon?.ownerId === 'c-wang',
)
ok(
  'S2 五号线档案有转派申请无短信外呼',
  archives('im-g-line5').some((a) => a.action === '转派申请') &&
    !archives('im-g-line5').some((a) => a.action === '短信催办') &&
    !archives('im-g-line5').some((a) => a.action === '语音外呼'),
)
ok(
  'S2 五号线有拉人系统消息',
  (line5?.messages ?? []).some((m) => m.kind === 'system' && /拉入本异常协同群/.test(m.text)),
)

const line6 = conv('im-g-line6')
ok('S2 六号线 timeout_abnormal', line6?.lifecycle === 'timeout_abnormal')
ok('S2 六号线已升级未认领', !!line6?.messages.find((m) => m.kind === 'andon_card')?.andon?.escalated)
ok(
  'S2 六号线升级后仍可认领',
  imStore.canAndonCardActions(
    line6,
    line6?.messages.find((m) => m.kind === 'andon_card'),
  ),
)
ok('S2 六号线档案 Andon升级 abnormal', archives('im-g-line6').some((a) => a.action === 'Andon升级' && a.abnormal))

const cool = conv('im-g-bin-cool')
ok('S5 容器回收冷静期', cool?.lifecycle === 'settling' && cool?.dissolvePending)
ok('S5 有解散预告卡', cool?.messages.some((m) => m.kind === 'dissolve_notice'))
ok(
  'S5 冷静期档案含回写/办结/解散预告',
  ['结论回写', '办结', '解散预告'].every((act) =>
    archives('im-g-bin-cool').some((a) => a.action === act),
  ),
)

const done = conv('im-g-out-done')
ok('S5 出库已解散', done?.dissolved && done?.lifecycle === 'closed')
ok('S5 出库行程普通办结', journey('im-g-out-done')?.level === 'normal')

const manual = conv('im-g-qc-manual')
ok('S5 人工解散群 dissolved', manual?.dissolved)
ok(
  'S5 人工解散档案',
  archives('im-g-qc-manual').some((a) => a.action === '解散群' && a.result.includes('人工')),
)
ok('S5 人工行程 dissolveMode=manual', journey('im-g-qc-manual')?.dissolveMode === 'manual')

ok('RMA 超时群仍可催办', imStore.isAiPush(conv('im-g-rma-timeout')))

const AI_PUSH_IDS = [
  'im-g-line4',
  'im-g-line5',
  'im-g-line6',
  'im-g-line7',
  'im-g-bin-cool',
  'im-g-out-done',
  'im-g-rma-timeout',
  'im-g-qc-manual',
]
for (const id of AI_PUSH_IDS) {
  const c = conv(id)
  const th = SEED_THREADS.find((t) => t.id === c?.assistantThreadId)
  const task = SEED_TASKS.find((t) => t.id === c?.matterId)
  const dx = th?.messages.find((m) => m.id === c?.originAssistantMsgId)
  const cap = th?.messages.find((m) => m.id === c?.originCaptureMsgId)
  ok(`${id} 绑定助理线程`, !!c?.assistantThreadId)
  ok(`${id} 入诊+诊断+定位完整`, !!(c?.originCaptureMsgId && c?.originAssistantMsgId && c?.originLocator))
  ok(`${id} 助理会话存在`, !!th)
  ok(`${id} 入诊消息在助理会话`, !!cap)
  ok(`${id} 诊断消息在助理会话`, !!dx)
  ok(`${id} 工作记录同会话`, task?.sessionId === c?.assistantThreadId)
  ok(
    `${id} 诊断卡绑定本事项`,
    !dx?.collabSuggest || dx.collabSuggest.matterId === c?.matterId,
  )
  ok(
    `${id} 诊断卡回群本会话`,
    !dx?.collabSuggest?.returnConvId || dx.collabSuggest.returnConvId === id,
  )
  ok(
    `${id} 定位与诊断卡含群名`,
    (c?.originLocator ?? '').includes(`「${c.title}」`) &&
      (!dx?.collabSuggest ||
        dx.collabSuggest.groupTitle === c.title ||
        (dx.collabSuggest.originLocator ?? '').includes(`「${c.title}」`)),
  )
  const open = c?.messages.find((m) => m.kind === 'ai_open')
  ok(
    `${id} 开场含入诊定位`,
    /入诊定位/.test(open?.text ?? '') && open?.text.includes(c.originCaptureMsgId),
  )
  ok(
    `${id} 档案有助理建群`,
    archives(id).some((a) => a.action === '建群' && a.channel === 'assistant'),
  )
  ok(
    `${id} 档案有同步助理且含定位`,
    archives(id).some((a) => a.action === '同步助理' && /定位/.test(a.result)),
  )
  const jy = journey(id)
  ok(`${id} 行程过程含入诊`, /入诊/.test(jy?.processBrief ?? ''))
  ok(`${id} 工作记录有起因`, !!(task?.storyBrief?.origin && /#m-/.test(task.storyBrief.origin)))
  ok(
    `${id} 助理有进度回写`,
    th?.messages.some(
      (m) =>
        m.role === 'assistant' &&
        /协同进度同步/.test(m.text) &&
        (m.text.includes(c.matterId) || m.text.includes(c.matterTitle)),
    ),
  )
}

ok(
  '每条 AI 推动场景都有行程',
  AI_PUSH_IDS.every((id) => !!journey(id)),
)

imStore.selectConv('im-g-line4')
imStore.returnToAssistant()
ok('回助理打开线体对照会话', v2Store.activeThreadId.value === 'th-ws-andon')
ok(
  '回助理高亮四号线诊断',
  v2Store.focusMessageId.value === conv('im-g-line4')?.originAssistantMsgId,
)

imStore.meId.value = 'c-zhang'
v2Store.setJob('warehouse')
v2Store.actOnCollabSuggest(dx('th-wh-inbound', 'm-in-6').collabSuggest)
const a17 = imStore.findExistingByMatter('tk-wh-01')
imStore.selectConv(a17.id)
ok(
  '建群后诊断卡已是回群',
  imStore.resolveCollabSuggest(dx('th-wh-inbound', 'm-in-6').collabSuggest).actionMode === 'return',
)
ok(
  '建群后治理有 A-17 行程',
  !!imStore.journeys.value.find((j) => j.matterId === 'tk-wh-01' && j.convId === a17.id),
)
imStore.askAssistantWithCore()
ok(
  '同步事件状态锚定 A-17 诊断',
  v2Store.focusMessageId.value === a17?.originAssistantMsgId,
)
ok(
  '同步摘要含定位',
  v2Store.activeThread.value.messages.some((m) => /定位：/.test(m.text) && /tk-wh-01/.test(m.text)),
)

v2Store.actOnCollabSuggest(dx('th-wh-inbound', 'm-in-urgent').collabSuggest)
const urgent = imStore.findExistingByMatter('tk-wh-05')
imStore.selectConv(urgent.id)
imStore.recordAction('催办')
ok(
  'S1 紧急补料催办可写入',
  archives(urgent.id).some((a) => a.action === '催办'),
)

imStore.selectConv('im-g-line4')
imStore.confirmAndonOnsite()
ok('S2 四号线点击现场确认会打开弹层', imStore.andonOnsiteOpen.value === true)
imStore.submitAndonOnsite('matched')
ok(
  'S2 四号线现场确认可走通',
  !!imStore.findAndon(imStore.activeConv.value)?.confirmedAt &&
    imStore.andonOnsiteOpen.value === false,
)

const line7 = conv('im-g-line7')
const expired = line7?.messages.find((m) => m.kind === 'andon_offer')?.reassignOffer
ok('S2 七号线接应卡已作废', expired?.status === 'expired' && !imStore.findAndon(line7)?.pendingOffer)
ok(
  'S2 七号线主持@未接应人',
  (line7?.messages ?? []).some((m) => m.kind === 'text' && /行政警告/.test(m.text)),
)
ok(
  'S2 七号线主持重发异常卡',
  (line7?.messages ?? []).some((m) => m.kind === 'andon_card' && !m.andon?.superseded) &&
    (line7?.messages ?? []).some((m) => m.andon?.superseded),
)
ok(
  'S2 七号线个人超时异常档',
  archives('im-g-line7').some((a) => a.action === '超时异常' && a.actorId === 'c-liu' && a.abnormal),
)

imStore.meId.value = 'c-liu'
imStore.selectConv('im-g-line5')
ok('S2 仓管身份可接应五号线', imStore.isAndonOfferTarget(offer))
imStore.acceptAndonOffer()
ok(
  'S2 五号线接受后责任转移',
  imStore.findAndon(imStore.activeConv.value)?.ownerId === 'c-liu',
)

if (fails.length) {
  console.log(`\nFAIL · ${fails.length} 项\n${fails.map((f) => '  - ' + f).join('\n')}`)
  process.exit(1)
}
console.log('\nPASS · 多种子链路对账')
