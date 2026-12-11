/**
 * S2 · 异常 Andon 业务闭环（种子群 + 管理台模拟 + 三键 + S1 催办复用）
 * 用法：cd product-flow-studio && npx vite-node scripts/im-s2-andon-loop.mjs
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

function andonMsg(conv) {
  return conv?.messages.find((m) => m.kind === 'andon_card')
}

function taskMsg(conv) {
  return conv?.messages.find((m) => m.kind === 'task_card' && m.matterId === conv.matterId)
}

console.log('Buddy v2 · S2 异常 Andon 业务闭环\n')

ok('S2 种子未预建二号线群', !imStore.findExistingByMatter('tk-ws-02'))
const dxL2 = v2Store.threads.value.find((th) => th.id === 'th-ws-board')?.messages.find((m) => m.id === 'm-bd-3')
ok('S2 诊断卡为建群建议', dxL2?.collabSuggest?.actionMode === 'create')
imStore.meId.value = 'c-wang'
v2Store.setJob('workshop')
v2Store.actOnCollabSuggest(dxL2.collabSuggest)
const line = imStore.findExistingByMatter('tk-ws-02')
ok('接受建议后才有二号线推动群', !!line)
ok(
  'S2 回助理应变回群',
  imStore.resolveCollabSuggest(dxL2.collabSuggest).actionMode === 'return',
)
ok(
  'S2 工作记录名=群名',
  v2Store.tasks.value.find((t) => t.id === 'tk-ws-02')?.title === line.title,
)
ok('为 AI 推动', imStore.isAiPush(line))
ok('绑定事项 tk-ws-02', line?.matterId === 'tk-ws-02')
const card = andonMsg(line)
ok('有异常卡', !!card?.andon)
ok('种子待认领', !card?.andon?.ownerId && !card?.andon?.escalated)
ok('种子有任务卡（S1 催办/回写）', !!taskMsg(line))
ok('未超时 lifecycle=open', line?.lifecycle === 'open')

imStore.selectConv(line.id)
ok('异常卡可操作', imStore.canAndonCardActions(imStore.activeConv.value, card))
ok('任务卡可出三键', imStore.canMatterCardActions(imStore.activeConv.value, taskMsg(line)))

imStore.confirmAndonOnsite()
ok('未认领不能现场确认', !imStore.findAndon(imStore.activeConv.value)?.confirmedAt)

imStore.selectConv('im-g-rma-timeout')
ok('切到审批群（无异常卡）', imStore.activeConvId.value === 'im-g-rma-timeout')
ok('审批群没有异常卡', !imStore.findAndon(imStore.activeConv.value))
imStore.closeMatterCase()
imStore.simulateAndonEscalate()
ok(
  '未打开事件详情则不跨群升级',
  imStore.activeConvId.value === 'im-g-rma-timeout',
  imStore.activeConvId.value,
)
ok(
  '未打开详情会提示',
  /请先在事件档案打开/.test(imStore.toast.value),
  imStore.toast.value,
)
imStore.openMatterCase('tk-ws-02')
ok(
  '详情对准二号线',
  imStore.adminEventSim.value.matterId === 'tk-ws-02' && imStore.adminEventSim.value.escalate.ok,
)
imStore.simulateAndonEscalate()
ok(
  '管理端模拟不切当前聊天窗口',
  imStore.activeConvId.value === 'im-g-rma-timeout',
  imStore.activeConvId.value,
)
ok(
  '打开二号线详情后模拟才打到该群',
  line?.lifecycle === 'timeout_abnormal',
)
ok('异常卡 marked escalated', !!imStore.findAndon(line)?.escalated)
ok(
  '仍未认领（超时不代认领）',
  !imStore.findAndon(line)?.ownerId,
)
ok(
  '升级后三键仍可点',
  imStore.canAndonCardActions(line, andonMsg(line)),
)
ok(
  '群内有超时升级系统消息',
  (line?.messages ?? []).some(
    (m) => m.kind === 'system' && /超时升级/.test(m.text) && /仍可继续/.test(m.text),
  ),
)
ok(
  '时间线有升级',
  (line?.timeline ?? []).some((t) => t.kind === 'escalate'),
)
imStore.selectConv(line.id)
ok(
  '档案有 Andon升级且 abnormal',
  imStore.archives.value.some(
    (a) => a.action === 'Andon升级' && a.convId === line.id && a.abnormal,
  ),
)

imStore.recordAction('催办')
ok(
  '超时挂起仍可催办',
  (imStore.activeConv.value?.timeline ?? []).some((t) => t.kind === 'nudge'),
)
ok(
  '档案有催办',
  imStore.archives.value.some((a) => a.action === '催办' && a.convId === line.id),
)

imStore.claimAndon()
ok('升级后认领成功', !!imStore.findAndon(imStore.activeConv.value)?.ownerId)
ok('认领后挂起解除 lifecycle=open', imStore.activeConv.value?.lifecycle === 'open')
ok(
  '档案有认领',
  imStore.archives.value.some((a) => a.action === '认领' && a.convId === line.id),
)
ok(
  '时间线有认领',
  (imStore.activeConv.value?.timeline ?? []).some((t) => t.kind === 'claim'),
)
ok(
  '认领是操作人气泡不是系统小字',
  (imStore.activeConv.value?.messages ?? []).some(
    (m) => m.kind === 'text' && m.fromId === imStore.meId.value && /已认领/.test(m.text),
  ) &&
    !(imStore.activeConv.value?.messages ?? []).some(
      (m) => m.kind === 'system' && /【认领】/.test(m.text),
    ),
)

const beforeRe = imStore.findAndon(imStore.activeConv.value)?.ownerId
const requester = imStore.meId.value
const line2BeforeLiu = imStore.activeConv.value?.memberIds.includes('c-liu')
imStore.reassignAndon('c-liu')
ok(
  '转派申请不立刻改责任人',
  imStore.findAndon(imStore.activeConv.value)?.ownerId === beforeRe,
)
ok(
  '有待接应',
  imStore.findAndon(imStore.activeConv.value)?.pendingOffer?.status === 'pending',
)
ok(
  'AI 将不在群的人拉入',
  !line2BeforeLiu && imStore.activeConv.value?.memberIds.includes('c-liu'),
)
ok(
  '转派当时只有群内 IM',
  JSON.stringify(imStore.findAndon(imStore.activeConv.value)?.pendingOffer?.channels) ===
    JSON.stringify(['im']),
)
ok(
  '群内有拉人系统消息',
  (imStore.activeConv.value?.messages ?? []).some(
    (m) => m.kind === 'system' && /拉入本异常协同群/.test(m.text),
  ),
)
ok(
  '转派是操作人气泡',
  (imStore.activeConv.value?.messages ?? []).some(
    (m) => m.kind === 'text' && /转派给 刘仓管/.test(m.text),
  ),
)
ok(
  '档案有转派申请',
  imStore.archives.value.some((a) => a.action === '转派申请' && a.convId === line.id),
)
ok(
  '转派当时不发短信外呼',
  !imStore.archives.value.some((a) => a.action === '短信催办' && a.convId === line.id) &&
    !imStore.archives.value.some((a) => a.action === '语音外呼' && a.convId === line.id),
)
ok(
  '群内有接应卡',
  (imStore.activeConv.value?.messages ?? []).some((m) => m.kind === 'andon_offer'),
)
imStore.openMatterCase('tk-ws-02')
imStore.simulateReassignTimeout()
ok(
  '接应超时记异常 lifecycle',
  imStore.activeConv.value?.lifecycle === 'timeout_abnormal',
)
const timeoutEv = (imStore.activeConv.value?.timeline ?? []).find((e) => e.label === '接应超时')
ok('接应超时进度为错误态', imStore.timelineTone(timeoutEv) === 'error')
imStore.jumpToTimeline(timeoutEv)
ok(
  '进度点击定位到行政警告',
  /行政警告/.test(
    (imStore.activeConv.value?.messages ?? []).find((m) => m.id === imStore.focusImMsgId.value)
      ?.text ?? '',
  ),
)
ok(
  '主持@未接应人行政警告',
  (imStore.activeConv.value?.messages ?? []).some(
    (m) =>
      m.kind === 'text' &&
      m.fromId === 'buddy-ai' &&
      /行政警告/.test(m.text) &&
      (m.mentionIds ?? []).includes('c-liu'),
  ),
)
ok(
  '主持@认领人说明未接受并重发卡',
  (imStore.activeConv.value?.messages ?? []).some(
    (m) =>
      m.kind === 'text' &&
      m.fromId === 'buddy-ai' &&
      /未接受本轮转派/.test(m.text) &&
      /重发当前异常卡/.test(m.text),
  ),
)
ok(
  '临近/超时才短信+外呼+超时异常档',
  imStore.archives.value.some((a) => a.action === '短信催办' && a.convId === line.id) &&
    imStore.archives.value.some((a) => a.action === '语音外呼' && a.convId === line.id) &&
    imStore.archives.value.some(
      (a) =>
        a.action === '超时异常' &&
        a.convId === line.id &&
        a.abnormal &&
        a.actorId === 'c-liu',
    ),
)
const expiredOffer = (imStore.activeConv.value?.messages ?? []).find(
  (m) => m.kind === 'andon_offer',
)?.reassignOffer
ok('超时后主卡解锁转派', !imStore.findAndon(imStore.activeConv.value)?.pendingOffer)
ok(
  '旧异常卡留证不可点',
  (imStore.activeConv.value?.messages ?? []).some((m) => m.kind === 'andon_card' && m.andon?.superseded),
)
ok(
  '主持重发了当前异常卡',
  (imStore.activeConv.value?.messages ?? []).filter((m) => m.kind === 'andon_card').length >= 2 &&
    !imStore.findAndon(imStore.activeConv.value)?.superseded,
)
ok('接应卡作废不能再接受', expiredOffer?.status === 'expired')
imStore.meId.value = 'c-liu'
imStore.acceptAndonOffer()
ok(
  '作废后接受无效',
  imStore.findAndon(imStore.activeConv.value)?.ownerId !== 'c-liu',
)
imStore.openAndonTimeoutNote(expiredOffer?.id)
imStore.andonTimeoutNote.value = '当时在拆机未看到站内通知'
imStore.submitAndonTimeoutNote()
ok(
  '可补超时未接理由',
  imStore.archives.value.some(
    (a) => a.action === '补超时理由' && a.convId === line.id && /拆机/.test(a.result),
  ),
)
imStore.meId.value = requester

imStore.confirmAndonOnsite()
ok('打开现场确认层', imStore.andonOnsiteOpen.value === true)
imStore.submitAndonOnsite('scene_abnormal')
ok('无图视频不能确认异常', !imStore.findAndon(imStore.activeConv.value)?.confirmedAt)
imStore.submitAndonOnsite('matched')
ok('情况属实可零附件过', !!imStore.findAndon(imStore.activeConv.value)?.confirmedAt)
ok(
  '情况属实不自动办结',
  imStore.activeConv.value?.lifecycle !== 'settling' &&
    imStore.activeConv.value?.lifecycle !== 'closed',
)
ok('情况属实后必须回写才能结案', imStore.awaitingRewrite(imStore.activeConv.value) === true)
ok(
  '接应超时进度仅一格',
  (imStore.activeConv.value?.timeline ?? []).filter((e) => e.label === '接应超时').length === 1,
)
ok(
  '核实后队尾发回写任务卡',
  imStore.liveTaskCard(imStore.activeConv.value)?.matterStatus === '待回写结案',
)
ok(
  '开场任务卡不再出三键',
  !imStore.canMatterCardActions(imStore.activeConv.value, taskMsg(imStore.activeConv.value)),
)
ok(
  '新回写卡可出三键',
  imStore.canMatterCardActions(
    imStore.activeConv.value,
    imStore.liveTaskCard(imStore.activeConv.value),
  ),
)
ok(
  '主持提示回写结案',
  (imStore.activeConv.value?.messages ?? []).some(
    (m) => m.fromId === 'buddy-ai' && /回写/.test(m.text) && /解散/.test(m.text),
  ),
)
ok(
  '档案有现场确认',
  imStore.archives.value.some((a) => a.action === '现场确认' && a.convId === line.id),
)

imStore.selectConv(line.id)
imStore.openMatterCase('tk-ws-02')
imStore.simulateAndonEscalate()
ok(
  '已认领再模拟不二次升级',
  /认领|已升级过/.test(imStore.toast.value),
  imStore.toast.value,
)
ok(
  '已认领会话仍挂超时异常账',
  imStore.activeConv.value?.lifecycle === 'timeout_abnormal',
)

const line5 = imStore.conversations.value.find((c) => c.id === 'im-g-line5')
ok(
  '五号线种子仍待刘仓管接应（未被前面模拟误伤）',
  imStore.findAndon(line5)?.pendingOffer?.status === 'pending' &&
    imStore.findAndon(line5)?.pendingOffer?.toId === 'c-liu',
)
imStore.selectConv('im-g-rma-timeout')
imStore.openMatterCase('tk-ws-02')
imStore.simulateReassignTimeout()
ok(
  '模拟后仍停在当前聊天（不跳群）',
  imStore.activeConvId.value === 'im-g-rma-timeout',
  imStore.activeConvId.value,
)
ok(
  '二号线详情已过转派节点时模拟不改五号线',
  imStore.findAndon(line5)?.pendingOffer?.status === 'pending',
)
imStore.selectConv('im-g-line5')
imStore.closeMatterCase()
ok('进入 IM 治理时是事件列表', !imStore.selectedMatterId.value)
imStore.openMatterCase('tk-ws-08')
ok('从列表点进五号线详情', imStore.selectedMatterId.value === 'tk-ws-08')
ok(
  '五号线详情可模拟转派超时',
  imStore.adminEventSim.value.reassignTimeout.ok &&
    /刘仓管/.test(imStore.adminEventSim.value.node),
)
imStore.simulateReassignTimeout()
ok(
  '打开五号线详情后接应作废',
  !imStore.findAndon(line5)?.pendingOffer,
)
ok(
  '五号线主持行政警告',
  (line5?.messages ?? []).some(
    (m) => m.kind === 'text' && m.fromId === 'buddy-ai' && /行政警告/.test(m.text),
  ),
)
ok(
  '五号线重发异常卡',
  (line5?.messages ?? []).filter((m) => m.kind === 'andon_card').length >= 2 &&
    !imStore.findAndon(line5)?.superseded,
)
ok(
  '五号线同步助理有转派超时节点',
  /转派超时/.test(line5?.lastSyncBrief ?? '') &&
    imStore.archives.value.some((a) => a.action === '同步助理' && a.convId === 'im-g-line5'),
)

const fresh = {
  matterId: `tk-s2-${Date.now()}`,
  matterTitle: '产线异常上报 · 线体试跑',
  diagnosis: '停线缺料 Andon 自测',
  question: '@王班长 数量？',
  stakeholderIds: ['c-wang', 'c-zhang'],
  preferredKind: 'group',
  scene: 'andon',
  assistantThreadId: 'th-ws-board',
}
const newId = imStore.startFromSuggest(fresh, 'workshop')
const created = imStore.conversations.value.find((c) => c.id === newId)
ok('看板入诊新建通道含异常卡', created?.messages.some((m) => m.kind === 'andon_card'))
ok('新建通道含任务卡', created?.messages.some((m) => m.kind === 'task_card'))
ok('新建通道含 AI 开场', created?.messages.some((m) => m.kind === 'ai_open'))
ok(
  '新卡待认领',
  !andonMsg(created)?.andon?.ownerId && !andonMsg(created)?.andon?.escalated,
)
ok('新通道可出异常三键', imStore.canAndonCardActions(created, andonMsg(created)))

imStore.selectConv(newId)
imStore.openMatterCase(fresh.matterId)
imStore.simulateAndonEscalate()
ok(
  '新通道模拟升级 lifecycle=timeout_abnormal',
  imStore.activeConv.value?.lifecycle === 'timeout_abnormal',
)
ok(
  '新通道档案有 Andon升级',
  imStore.archives.value.some((a) => a.action === 'Andon升级' && a.convId === newId),
)
ok(
  '新通道升级后仍可认领',
  imStore.canAndonCardActions(imStore.activeConv.value, andonMsg(imStore.activeConv.value)),
)
imStore.claimAndon()
ok('新通道升级后认领成功', !!imStore.findAndon(imStore.activeConv.value)?.ownerId)
ok('新通道认领后 lifecycle=open', imStore.activeConv.value?.lifecycle === 'open')

imStore.addOnsiteMockImage()
imStore.onsiteNote.value = '进料口仍卡滞，传感器漂移'
imStore.andonOnsiteOpen.value = true
imStore.submitAndonOnsite('scene_abnormal')
ok(
  '带证现场异常可提交',
  imStore.findAndon(imStore.activeConv.value)?.confirmKind === 'scene_abnormal',
)
ok(
  '现场异常档案 abnormal',
  imStore.archives.value.some((a) => a.action === '现场异常' && a.abnormal && a.convId === newId),
)

const keepOwner = imStore.findAndon(imStore.activeConv.value)?.ownerId
imStore.reassignAndon('c-chen')
ok('再转派进入待接应', imStore.findAndon(imStore.activeConv.value)?.pendingOffer?.toId === 'c-chen')
imStore.meId.value = 'c-chen'
imStore.andonRejectReason.value = '正在处理另一条线体，暂不能接'
imStore.rejectAndonOffer()
ok(
  '拒绝后责任人不变',
  imStore.findAndon(imStore.activeConv.value)?.ownerId === keepOwner,
)
ok('拒绝后无待接应', !imStore.findAndon(imStore.activeConv.value)?.pendingOffer)
ok(
  '档案有拒绝原因',
  imStore.archives.value.some(
    (a) => a.action === '拒绝转派' && a.result?.includes('另一条线体'),
  ),
)
ok(
  '拒绝是操作人气泡并回传发起人',
  (imStore.activeConv.value?.messages ?? []).some(
    (m) => m.kind === 'text' && m.fromId === 'c-chen' && /不接这单/.test(m.text) && /另一条线体/.test(m.text),
  ),
)

if (fails.length) {
  console.log(`\nFAIL · ${fails.length} 项\n${fails.map((f) => '  - ' + f).join('\n')}`)
  process.exit(1)
}
console.log('\nPASS · S2 异常 Andon 业务闭环')
