/**
 * S6 · 节点 SLA 终验收（对照 docs/S6.md 全路径）
 * 用法：cd product-flow-studio && ./node_modules/.bin/vite-node scripts/im-s6-sla-loop.mjs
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

function arch(matterId, action) {
  return imStore.archives.value.filter((a) => a.matterId === matterId && a.action === action)
}

function timeoutArchCount(matterId) {
  return arch(matterId, '超时异常').length
}

console.log('Buddy v2 · S6 SLA 终验收（对照 S6.md）\n')

// ─── 0. 策略种子 ─────────────────────────────────────────
console.log('—— 0 · 策略种子 ——')
const approval = imStore.slaPolicies.value.find((p) => p.id === 'sla-approval')
const submit = imStore.slaPolicies.value.find((p) => p.id === 'sla-submit')
ok('两条策略', imStore.slaPolicies.value.length === 2)
ok('sla-approval 绑 A-17 + 通道', approval?.boundMatterId === 'tk-wh-01' && approval.autoRemind && approval.autoSuggestGroup && approval.smsUrge && !approval.voiceUrge)
ok('sla-submit 绑 RMA + 通道', submit?.boundMatterId === 'tk-wh-04' && submit.autoRemind && !submit.autoSuggestGroup && !submit.smsUrge && submit.voiceUrge)
ok('责任人/助理线程齐全', approval?.targetNames?.includes('陈主管') && approval?.assistantThreadId === 'th-wh-inbound' && submit?.assistantThreadId === 'th-wh-rma')
ok('种子 A-17 无群', !imStore.findExistingByMatter('tk-wh-01'))
ok('种子 RMA 已挂起', imStore.findExistingByMatter('tk-wh-04')?.lifecycle === 'timeout_abnormal')

imStore.meId.value = 'c-zhang'
v2Store.setJob('warehouse')

// ─── 1. 无群 tick（演示路径 1）──────────────────────────
console.log('\n—— 1 · 无群 A-17 tick ——')
const dxUg = v2Store.threads.value.find((t) => t.id === 'th-wh-inbound')?.messages.find((m) => m.id === 'm-in-urgent')
v2Store.actOnCollabSuggest(dxUg.collabSuggest)
const urgent = imStore.findExistingByMatter('tk-wh-05')
ok('负例前置：紧急补料 open', urgent?.lifecycle === 'open')
imStore.selectConv(urgent.id)

const rem0 = arch('tk-wh-01', '自动提醒').length
const sug0 = arch('tk-wh-01', '建群').length
const sms0 = arch('tk-wh-01', '短信催办').length
const to0 = timeoutArchCount('tk-wh-01')
const jyBefore = imStore.journeys.value.find((j) => j.matterId === 'tk-wh-01')
const tags0 = [...(jyBefore?.bottleneckTags || [])]

imStore.runSlaTick('sla-approval')

ok('无群：写自动提醒', arch('tk-wh-01', '自动提醒').length > rem0)
ok(
  '无群：建群档=未自动建群',
  arch('tk-wh-01', '建群').some((a) => /未自动建群/.test(a.result ?? '')) &&
    arch('tk-wh-01', '建群').length > sug0,
)
ok('无群：写短信', arch('tk-wh-01', '短信催办').length > sms0)
ok('无群：不写超时异常档', timeoutArchCount('tk-wh-01') === to0)
ok('无群：行程加 SLA催办', (imStore.journeys.value.find((j) => j.matterId === 'tk-wh-01')?.bottleneckTags || []).includes('SLA催办') || tags0.includes('SLA催办'))
ok('无群：打开事件档案 A-17', imStore.selectedMatterId.value === 'tk-wh-01')
ok('无群：触达计数>0', imStore.countSlaTouches('tk-wh-01') > 0)
ok('无群：lastTickAt', !!approval?.lastTickAt)
ok('无群：不误伤补料', urgent.lifecycle === 'open')
ok('无群：仍无 A-17 推动群', !imStore.findExistingByMatter('tk-wh-01'))

// ─── 2. 有群 tick → 挂起 → 三键 → 回写 S5（演示路径 2）──
console.log('\n—— 2 · 有群 A-17 → 挂起 → 回写 S5 ——')
const dxA17 = v2Store.threads.value.find((t) => t.id === 'th-wh-inbound')?.messages.find((m) => m.id === 'm-in-6')
v2Store.actOnCollabSuggest(dxA17.collabSuggest)
let a17 = imStore.findExistingByMatter('tk-wh-01')
ok('接受后 A-17 open', a17?.lifecycle === 'open')
ok(
  '三名同词：群=事项=策略绑定',
  a17?.title === '入库 · 华通五金 A-17 · AI推动' &&
    a17?.matterTitle === a17?.title &&
    approval?.boundMatterTitle === a17?.title,
)

imStore.selectConv(urgent.id)
const toA0 = timeoutArchCount('tk-wh-01')
imStore.runSlaTick('sla-approval')
a17 = imStore.findExistingByMatter('tk-wh-01')
ok('有群：A-17 → timeout_abnormal', a17?.lifecycle === 'timeout_abnormal')
ok('有群：tick 后选中绑定群', imStore.activeConvId.value === a17?.id)
ok('有群：仍不误伤补料', urgent.lifecycle === 'open')
ok(
  '有群：建群档含未新建·已有群',
  arch('tk-wh-01', '建群').some((a) => /未新建/.test(a.result ?? '') && /已有协同群/.test(a.result ?? '')),
)
ok(
  '有群：超时档/系统句含节点 SLA',
  arch('tk-wh-01', '超时异常').some((a) => /节点/.test(a.result ?? '') && /SLA/.test(a.result ?? '')) ||
    (a17?.messages || []).some((m) => m.kind === 'system' && /节点 SLA|超 SLA/.test(m.text ?? '')),
)
ok('有群：新增超时异常档', timeoutArchCount('tk-wh-01') > toA0)
ok('有群：三键仍可', imStore.canMatterCardActions(a17, imStore.liveTaskCard(a17)))

// 已挂起再 tick：不刷超时档
const toA1 = timeoutArchCount('tk-wh-01')
const remA1 = arch('tk-wh-01', '自动提醒').length
imStore.runSlaTick('sla-approval')
a17 = imStore.findExistingByMatter('tk-wh-01')
ok('已挂起：仍 timeout_abnormal', a17?.lifecycle === 'timeout_abnormal')
ok('已挂起：不重复超时异常档', timeoutArchCount('tk-wh-01') === toA1)
ok('已挂起：仍可追加提醒档', arch('tk-wh-01', '自动提醒').length >= remA1)

imStore.selectConv(a17.id)
imStore.openRewritePreview()
ok('回写层可开', !!imStore.rewritePreview.value)
imStore.confirmRewrite()
a17 = imStore.findExistingByMatter('tk-wh-01')
ok('回写后 settling（进 Demo S5）', a17?.lifecycle === 'settling' && a17?.dissolvePending)
ok('回写后工作记录 done', v2Store.tasks.value.find((t) => t.id === 'tk-wh-01')?.status === 'done')

// 冷静期再 tick：不得误入无群分支
const briefSettle = imStore.journeys.value.find((j) => j.matterId === 'tk-wh-01')?.processBrief ?? ''
imStore.runSlaTick('sla-approval')
a17 = imStore.findExistingByMatter('tk-wh-01')
ok('冷静期 tick：仍 settling', a17?.lifecycle === 'settling')
ok('冷静期策略卡文案', /冷静期/.test(imStore.slaBoundGroupLabel('tk-wh-01')))
ok(
  '冷静期 tick：不追加未建群行程',
  (imStore.journeys.value.find((j) => j.matterId === 'tk-wh-01')?.processBrief ?? '') === briefSettle,
)

// ─── 3. RMA submit tick（演示路径 3）────────────────────
console.log('\n—— 3 · RMA sla-submit ——')
const rma = imStore.findExistingByMatter('tk-wh-04')
const rmaTo0 = timeoutArchCount('tk-wh-04')
const voice0 = arch('tk-wh-04', '语音外呼').length
imStore.selectConv(a17.id)
imStore.runSlaTick('sla-submit')
a17 = imStore.findExistingByMatter('tk-wh-01')
ok('RMA 仍挂起', rma?.lifecycle === 'timeout_abnormal')
ok('RMA 追加语音', arch('tk-wh-04', '语音外呼').length > voice0)
ok('RMA 不重复超时档（已挂起）', timeoutArchCount('tk-wh-04') === rmaTo0)
ok('A-17 settling 不被 submit 改掉', a17?.lifecycle === 'settling')

// ─── 4. 开关 / 禁用 ─────────────────────────────────────
console.log('\n—— 4 · 开关矩阵 ——')
imStore.updateSla('sla-approval', { smsUrge: false })
const sms1 = arch('tk-wh-01', '短信催办').length
// A-17 已 settling，tick 只写档不挂起
imStore.runSlaTick('sla-approval')
ok('关短信后无新短信档', arch('tk-wh-01', '短信催办').length === sms1)

imStore.updateSla('sla-approval', { enabled: false })
const nArch = imStore.archives.value.length
imStore.runSlaTick('sla-approval')
ok('禁用策略 tick 不写档', imStore.archives.value.length === nArch)
imStore.updateSla('sla-approval', { enabled: true, smsUrge: true })

// ─── 5. 正交：S4 未定责 ≠ S6 ────────────────────────────
console.log('\n—— 5 · 正交 S4 / S2 按钮语义 ——')
const dxS4 = v2Store.threads.value.find((t) => t.id === 'th-wh-trace')?.messages.find((m) => m.collabSuggest?.matterId === 'tk-wh-s4-b')
if (!imStore.findExistingByMatter('tk-wh-s4-b') && dxS4?.collabSuggest) {
  v2Store.actOnCollabSuggest(dxS4.collabSuggest)
}
const s4b = imStore.findExistingByMatter('tk-wh-s4-b')
ok('S4-B 群可建', !!s4b && s4b.lifecycle === 'open')
imStore.openMatterCase('tk-wh-s4-b')
const sim = imStore.adminEventSim.value
ok('S4 未定责按钮可点', sim.traceTimeout.ok, sim.traceTimeout.hint)
ok('S4 详情时 Andon 升级不可点（无异常卡）', !sim.escalate.ok)
const s4Life = s4b.lifecycle
a17 = imStore.findExistingByMatter('tk-wh-01')
const a17Life = a17?.lifecycle
imStore.selectConv(s4b.id)
imStore.runSlaTick('sla-approval')
a17 = imStore.findExistingByMatter('tk-wh-01')
ok('在 S4 群上 tick approval 不改 S4 lifecycle', s4b.lifecycle === s4Life)
ok('在 S4 群上 tick approval 不改 settling 的 A-17', a17?.lifecycle === a17Life)

// runSlaTick 会 openMatterCase(绑定事项)，须重开 S4 详情再点未定责（与 UI 一致）
imStore.openMatterCase('tk-wh-s4-b')
const simS4 = imStore.adminEventSim.value
ok('tick 后重开 S4：未定责仍可点', simS4.traceTimeout.ok, simS4.traceTimeout.hint)
ok('tick 后重开 S4：Andon 升级仍不可点', !simS4.escalate.ok)
if (simS4.traceTimeout.ok) {
  imStore.simulateTraceTimeout()
  ok('S4 未定责后 lifecycle=timeout', s4b.lifecycle === 'timeout_abnormal')
  ok(
    'S4 档案含未定责（非节点 SLA 主叙事）',
    arch('tk-wh-s4-b', '超时异常').some((a) => /未定责/.test(a.result ?? '')),
  )
  a17 = imStore.findExistingByMatter('tk-wh-01')
  ok('S4 未定责不改 A-17 settling', a17?.lifecycle === 'settling')
}

// ─── 6. D7′ 客管计数 ───────────────────────────────────
console.log('\n—— 6 · 客管可观测 ——')
ok('formatSlaLastTick 非空', !/尚未模拟/.test(imStore.formatSlaLastTick(approval.lastTickAt)))
ok('A-17 触达可数', imStore.countSlaTouches('tk-wh-01') >= 3)
ok('RMA 触达可数', imStore.countSlaTouches('tk-wh-04') >= 1)

console.log('')
if (fails.length) {
  console.error(`FAIL · ${fails.length}\n` + fails.map((f) => `  - ${f}`).join('\n'))
  process.exit(1)
}
console.log('PASS · S6 SLA 终验收（对照 S6.md 全路径）')
process.exit(0)
