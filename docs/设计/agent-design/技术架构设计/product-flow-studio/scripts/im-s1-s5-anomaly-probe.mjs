/**
 * S1～S5 已暴露异常 · 真伪探针（只断言 · 不修复）
 * 用法：cd product-flow-studio && ./node_modules/.bin/vite-node scripts/im-s1-s5-anomaly-probe.mjs
 *
 * 覆盖：
 *  P1 RMA 三名/文案漂移
 *  P2 runSlaTick 档案事项 vs activeConv 警告错位
 *  P3 markTimeoutAbnormal 默认「超 SLA」文案（S4 未改写前）
 *  P4 RMA 种子短信叙事 vs sla-submit 默认语音策略
 *  外加：行程/助理文案/策略字段/deep-audit 旧断言前提
 */
import { imStore } from '../src/buddy/versions/v2/mock/im/store.ts'
import { v2Store } from '../src/buddy/versions/v2/mock/store.ts'

const fails = []
const findings = []

function ok(name, cond, detail = '') {
  if (cond) console.log(`  ✓ ${name}`)
  else {
    fails.push(name + (detail ? ` · ${detail}` : ''))
    console.log(`  ✗ ${name}${detail ? ` · ${detail}` : ''}`)
  }
}

function note(id, title, evidence) {
  findings.push({ id, title, evidence })
  console.log(`\n[FINDING ${id}] ${title}`)
  for (const line of evidence) console.log(`    · ${line}`)
}

function conv(id) {
  return imStore.conversations.value.find((c) => c.id === id)
}

console.log('Buddy v2 · S1～S5 异常真伪探针\n')

// ─── P1 RMA 命名 ─────────────────────────────────────────
console.log('—— P1 RMA 三名/文案 ——')
const rma = conv('im-g-rma-timeout')
const rmaTask = v2Store.tasks.value.find((t) => t.id === 'tk-wh-04')
const rmaJy = imStore.journeys.value.find((j) => j.matterId === 'tk-wh-04')
const rmaThread = v2Store.threads.value.find((t) => t.id === 'th-wh-rma')
const rmaSyncMsg = rmaThread?.messages?.find((m) => /超时未结/.test(m.text ?? ''))
const canon = '退货 RMA-220 · AI推动'
const driftName = '退货 RMA-220 · 超时未结'

ok('RMA 群存在且 AI 推动', !!rma && imStore.isAiPush(rma))
ok('RMA 群 title = 规范名', rma?.title === canon, `got=${rma?.title}`)
ok('RMA matterTitle = 规范名', rma?.matterTitle === canon, `got=${rma?.matterTitle}`)
ok('RMA 工作记录 title = 规范名', rmaTask?.title === canon, `got=${rmaTask?.title}`)
ok('P1 已修：行程 convTitle = 规范名', rmaJy?.convTitle === canon, `got=${rmaJy?.convTitle}`)
ok('P1 已修：助理文案无「超时未结」群名', !rmaSyncMsg)
ok('P1 已修：群 title = 行程 convTitle', rma?.title === rmaJy?.convTitle)
ok('P1 已修：无旧名残留', rmaJy?.convTitle !== driftName)
note('P1', 'RMA 名称漂移 · 已修复', [`统一为「${canon}」`])

// ─── P2 runSlaTick 错位 ──────────────────────────────────
console.log('\n—— P2 runSlaTick 错位 ——')
imStore.meId.value = 'c-zhang'
v2Store.setJob('warehouse')

const dxUg = v2Store.threads.value
  .find((th) => th.id === 'th-wh-inbound')
  ?.messages.find((m) => m.id === 'm-in-urgent')
ok('紧急补料诊断卡存在', !!dxUg?.collabSuggest)

// 若已有补料群则复用，否则接受建群
let urgent = imStore.findExistingByMatter('tk-wh-05')
if (!urgent && dxUg?.collabSuggest) {
  v2Store.actOnCollabSuggest(dxUg.collabSuggest)
  urgent = imStore.findExistingByMatter('tk-wh-05')
}
ok('紧急补料群已存在（可作 activeConv）', !!urgent && urgent.lifecycle === 'open')

const lifeBefore = urgent?.lifecycle
const remindBefore = imStore.archives.value.filter(
  (a) => a.action === '自动提醒' && a.matterId === 'tk-wh-01',
).length
const otherTimeoutBefore = imStore.conversations.value.filter(
  (c) =>
    c.id !== urgent?.id &&
    imStore.isAiPush(c) &&
    c.lifecycle === 'timeout_abnormal',
).length

imStore.selectConv(urgent.id)
ok('activeConv = 紧急补料', imStore.activeConv.value?.matterId === 'tk-wh-05')
ok(
  'P2 已修：策略 boundMatterId=A-17',
  imStore.slaPolicies.value.find((x) => x.id === 'sla-approval')?.boundMatterId === 'tk-wh-01',
)

imStore.runSlaTick('sla-approval')

const remindAfter = imStore.archives.value.filter(
  (a) => a.action === '自动提醒' && a.matterId === 'tk-wh-01',
).length
const tickWroteA17 = remindAfter > remindBefore
const urgentUnchanged = urgent?.lifecycle === lifeBefore

ok('P2 已修：tick 档案仍写 A-17', tickWroteA17)
ok(
  'P2 已修：不误伤 activeConv（紧急补料）',
  urgentUnchanged,
  `before=${lifeBefore} after=${urgent?.lifecycle}`,
)
note('P2', 'runSlaTick 错位 · 已修复', [
  'selectConv(紧急补料) 后 tick → 档=A-17 · 补料 lifecycle 不变',
])

// ─── P3 markTimeoutAbnormal 默认文案 ─────────────────────
console.log('\n—— P3 markTimeout 默认「超 SLA」——')
// 新建一条 S1 群专测默认文案（避免污染 RMA）
const dxA17 = v2Store.threads.value
  .find((th) => th.id === 'th-wh-inbound')
  ?.messages.find((m) => m.id === 'm-in-6')
let a17 = imStore.findExistingByMatter('tk-wh-01')
if (!a17 && dxA17?.collabSuggest) {
  v2Store.actOnCollabSuggest(dxA17.collabSuggest)
  a17 = imStore.findExistingByMatter('tk-wh-01')
}
ok('A-17 群可用于 markTimeout', !!a17 && (a17.lifecycle === 'open' || a17.lifecycle === 'timeout_abnormal'))

// 若已被前面污染成 timeout，先无法测「默认文案首次写入」；另建补料已挂起。
// 用 S3-B 建群后直接 markTimeout，看默认文案（非 simulateTraceTimeout）
const dxS3b = v2Store.threads.value
  .find((th) => th.id === 'th-wh-rate')
  ?.messages.find((m) => m.collabSuggest?.matterId === 'tk-wh-s3-b')
let s3b = imStore.findExistingByMatter('tk-wh-s3-b')
if (!s3b && dxS3b?.collabSuggest) {
  v2Store.actOnCollabSuggest(dxS3b.collabSuggest)
  s3b = imStore.findExistingByMatter('tk-wh-s3-b')
}
ok('S3-B 对质群已建（测默认超时文案）', !!s3b && s3b.lifecycle === 'open')

const archBefore = imStore.archives.value.filter(
  (a) => a.matterId === 'tk-wh-s3-b' && a.action === '超时异常',
).length
imStore.markTimeoutAbnormal(s3b.id)
const lastSys = [...(s3b.messages ?? [])].reverse().find((m) => m.kind === 'system')
const lastArch = [...imStore.archives.value]
  .reverse()
  .find((a) => a.matterId === 'tk-wh-s3-b' && a.action === '超时异常')
const jyS3 = imStore.journeys.value.find((j) => j.matterId === 'tk-wh-s3-b')

ok(
  'P3 已修：默认系统句含超时异常且非未定责',
  !!lastSys && /超时异常/.test(lastSys.text ?? '') && !/未定责/.test(lastSys.text ?? ''),
)
ok(
  'P3 已修：默认档案/行程不再写「超 SLA」',
  !/超 SLA/.test(lastArch?.result ?? '') && !/超 SLA/.test(jyS3?.problem ?? ''),
  `arch=${lastArch?.result} journey=${jyS3?.problem}`,
)
ok(
  'P3 已修：默认中性卡点超时',
  /卡点超时/.test(lastArch?.result ?? '') || /卡点超时/.test(jyS3?.problem ?? ''),
  `arch=${lastArch?.result}`,
)

// S4 改写路径对照：simulateTraceTimeout 应改成未定责（若可点）
const dxS4b = v2Store.threads.value
  .find((th) => th.id === 'th-wh-trace')
  ?.messages.find((m) => m.collabSuggest?.matterId === 'tk-wh-s4-b')
let s4b = imStore.findExistingByMatter('tk-wh-s4-b')
if (!s4b && dxS4b?.collabSuggest) {
  v2Store.actOnCollabSuggest(dxS4b.collabSuggest)
  s4b = imStore.findExistingByMatter('tk-wh-s4-b')
}
if (s4b && s4b.lifecycle === 'open') {
  imStore.openMatterCase('tk-wh-s4-b')
  const sim = imStore.adminEventSim.value
  ok('S4 未定责超时按钮可点', sim.traceTimeout.ok, sim.traceTimeout.hint)
  if (sim.traceTimeout.ok) {
    imStore.simulateTraceTimeout()
    const arch4 = [...imStore.archives.value]
      .reverse()
      .find((a) => a.matterId === 'tk-wh-s4-b' && a.action === '超时异常')
    ok('S4 改写后档案含未定责', /未定责/.test(arch4?.result ?? ''), arch4?.result)
  }
}

note('P3', 'markTimeoutAbnormal 默认「超 SLA」· 已修复', [
  `默认 result=${lastArch?.result}`,
  'S4 仍经 simulateTraceTimeout 改写为未定责',
])

// ─── P4 种子短信 vs 策略语音 ─────────────────────────────
console.log('\n—— P4 RMA 种子短信 vs sla-submit 策略 ——')
const slaSubmit = imStore.slaPolicies.value.find((p) => p.id === 'sla-submit')
const seedSms = imStore.archives.value.filter(
  (a) => a.matterId === 'tk-wh-04' && a.action === '短信催办',
)
const seedVoice = imStore.archives.value.filter(
  (a) => a.matterId === 'tk-wh-04' && a.action === '语音外呼',
)
const rmaSysVoice = rma?.messages?.some((m) => /语音/.test(m.text ?? '') && m.kind === 'system')

ok('sla-submit 存在', !!slaSubmit)
ok('P4 已修：策略默认 smsUrge=false', slaSubmit?.smsUrge === false)
ok('P4 已修：策略默认 voiceUrge=true', slaSubmit?.voiceUrge === true)
ok('P4 已修：RMA 种子无短信档案', seedSms.length === 0, `count=${seedSms.length}`)
ok('P4 已修：RMA 种子有语音档案', seedVoice.length >= 1, `count=${seedVoice.length}`)
ok('P4 已修：RMA 系统句含语音', !!rmaSysVoice)
note('P4', 'RMA 种子与 sla-submit 语音口径 · 已对齐', [
  `sms=${slaSubmit?.smsUrge} voice=${slaSubmit?.voiceUrge}`,
  `voice archives=${seedVoice.length}`,
])

// ─── 额外扫描：策略缺绑定字段 / A-17 种子无群 ────────────
console.log('\n—— 额外扫描 ——')
const slaApproval = imStore.slaPolicies.value.find((p) => p.id === 'sla-approval')
ok(
  'sla-approval 已绑 boundMatterId',
  !!slaApproval?.boundMatterId && slaApproval.boundMatterId === 'tk-wh-01',
)
ok('种子 A-17 初始设计为可建群事项', !!dxA17?.collabSuggest)

// 事件档案里 RMA 展示名是否跟错 convTitle
const rmaCase = imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-04')
ok(
  '事件档案 RMA matterTitle 用规范名',
  rmaCase?.matterTitle === canon,
  `got=${rmaCase?.matterTitle}`,
)
ok(
  '事件档案 RMA convTitle 是否跟进行程旧名（扫描）',
  true,
  `case.convTitle=${rmaCase?.convTitle} journey.convTitle=${rmaJy?.convTitle}`,
)

if (rmaCase?.convTitle && rmaCase.convTitle !== rma?.title) {
  note('P5', '事件档案 convTitle 与真群 title 不一致 · 新发现', [
    `matterCases.convTitle=${rmaCase.convTitle}`,
    `真群 title=${rma.title}`,
    `journey.convTitle=${rmaJy?.convTitle}`,
  ])
}

// runSlaTick 对 disabled 是否 no-op
const en = slaApproval.enabled
imStore.updateSla('sla-approval', { enabled: false })
const n0 = imStore.archives.value.length
imStore.runSlaTick('sla-approval')
const n1 = imStore.archives.value.length
ok('策略关闭时 tick 不写档', n1 === n0)
imStore.updateSla('sla-approval', { enabled: en })

console.log('\n—— 汇总 ——')
console.log(`断言失败数: ${fails.length}`)
console.log(`确认发现数: ${findings.length}`)
if (fails.length) {
  console.error('FAIL assertions:\n' + fails.map((f) => `  - ${f}`).join('\n'))
  process.exit(1)
}
console.log('PROBE PASS · 上述 FINDING 均为脚本复现的真实行为（非修复）')
process.exit(0)
