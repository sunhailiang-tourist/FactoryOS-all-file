/**
 * S4 UX 流程探针：渐进性（未走到不该有）+ 三名一致（工作记录/事件/群）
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

function snapNames(label, matterId) {
  const task = v2Store.tasks.value.find((t) => t.id === matterId)
  const conv = imStore.conversations.value.find(
    (c) => c.matterId === matterId && imStore.isAiPush(c),
  )
  const jc = imStore.matterCases.value.find((c) => c.matterId === matterId)
  const jy = imStore.journeys.value.find((j) => j.matterId === matterId)
  const archTitles = [
    ...new Set(
      imStore.archives.value.filter((a) => a.matterId === matterId).map((a) => a.matterTitle),
    ),
  ]
  console.log(`  · ${label}`, {
    workRecord: task?.title,
    workStatus: task?.status,
    group: conv?.title ?? '(无群)',
    groupMatter: conv?.matterTitle ?? '(无)',
    event: jc?.matterTitle ?? jc?.title ?? '(无事件)',
    eventStatus: jc?.status,
    journey: jy?.matterTitle ?? '(无 journey)',
    archTitles,
  })
  return { task, conv, jc, jy, archTitles }
}

console.log('Buddy v2 · S4 UX 流程 / 三名一致探针\n')

const th = v2Store.threads.value.find((t) => t.id === 'th-wh-trace')
const dxB = th?.messages.find((m) => m.id === 'm-tr-b-dx')
const sug = dxB?.collabSuggest

console.log('—— T0 刷新后（未点接受）——')
snapNames('A 查结', 'tk-wh-s4-a')
const b0 = snapNames('B 待追责', 'tk-wh-s4-b')

ok('T0 · B 无群', !b0.conv)
ok(
  'T0 · B 无建群/催办/超时档案',
  !imStore.archives.value.some(
    (a) =>
      a.matterId === 'tk-wh-s4-b' &&
      ['建群', '催办', '超时异常', '结论回写', '办结', '解散预告'].includes(a.action),
  ),
)
ok('T0 · B 工作记录未办结', b0.task?.status === 'waiting_user')
ok(
  'T0 · 诊断卡 matterTitle = 工作记录名',
  sug?.matterTitle === b0.task?.title,
  `${sug?.matterTitle} vs ${b0.task?.title}`,
)
ok(
  'T0 · 种子三名口径（工作记录=事件=诊断事项）',
  b0.task?.title === b0.jc?.matterTitle &&
    b0.task?.title === b0.jy?.matterTitle &&
    b0.task?.title === sug?.matterTitle,
  `task=${b0.task?.title} case=${b0.jc?.matterTitle} jy=${b0.jy?.matterTitle} sug=${sug?.matterTitle}`,
)

const CANON_B = '领料断链追责 · AI推动'
ok('T0 · 将建群名口径', sug?.groupTitle === CANON_B, `实际 ${sug?.groupTitle}`)
ok(
  'T0 · 工作记录名 = 将建群名（接受前后不跳变）',
  b0.task?.title === sug?.groupTitle && sug?.matterTitle === sug?.groupTitle,
  `工作记录「${b0.task?.title}」/ 诊断「${sug?.matterTitle}」/ 群「${sug?.groupTitle}」`,
)

console.log('\n—— T1 点「接受建议并追责」后 ——')
imStore.meId.value = 'c-zhang'
v2Store.actOnCollabSuggest(sug)
const b1 = snapNames('B 已建群', 'tk-wh-s4-b')

ok('T1 · 才出现 AI 推动群', !!b1.conv && b1.conv.lifecycle === 'open')
ok(
  'T1 · 三名一致（工作记录=群名=matterTitle）',
  b1.task?.title === b1.conv?.title && b1.conv?.title === b1.conv?.matterTitle,
  `task=${b1.task?.title} group=${b1.conv?.title} matter=${b1.conv?.matterTitle}`,
)
ok(
  'T1 · 事件名=群名',
  (b1.jc?.matterTitle || b1.jc?.title) === b1.conv?.title,
  `event=${b1.jc?.matterTitle || b1.jc?.title} group=${b1.conv?.title}`,
)
ok(
  'T1 · journey 名=群名',
  b1.jy?.matterTitle === b1.conv?.title,
  `journey=${b1.jy?.matterTitle} group=${b1.conv?.title}`,
)
ok(
  'T1 · 档案标题=群名',
  b1.archTitles.length > 0 && b1.archTitles.every((t) => t === b1.conv?.title),
  `arch=${b1.archTitles.join('|')}`,
)
ok(
  'T1 · 群内有分歧/催办/任务卡',
  (b1.conv?.messages ?? []).some((m) => /分歧/.test(m.text ?? '')) &&
    (b1.conv?.messages ?? []).some((m) => /主持催办/.test(m.text ?? '')) &&
    (b1.conv?.messages ?? []).some((m) => m.kind === 'task_card'),
)
ok('T1 · 助理卡变回群 CTA', imStore.resolveCollabSuggest(sug).ctaLabel === '回到追责协同')

console.log('\n—— T2 治理「模拟未定责超时」——')
imStore.openMatterCase('tk-wh-s4-b')
imStore.simulateTraceTimeout()
const b2 = snapNames('B 超时', 'tk-wh-s4-b')
ok('T2 · lifecycle=timeout_abnormal', b2.conv?.lifecycle === 'timeout_abnormal')
ok(
  'T2 · 档案超时标题仍一致',
  imStore.archives.value.some(
    (a) =>
      a.matterId === 'tk-wh-s4-b' && a.action === '超时异常' && a.matterTitle === b2.conv?.title,
  ),
)

console.log('\n—— T3 结论回写 → 冷静期 ——')
imStore.selectConv(b2.conv.id)
imStore.openRewritePreview()
const draft = imStore.rewritePreview.value
ok('T3 · 回写草稿打开', !!draft && draft.matterId === 'tk-wh-s4-b')
ok(
  'T3 · 默认结论含责任（非考核88%）',
  /责任|定责|归属|认责/.test(draft?.conclusion ?? '') && !/88%/.test(draft?.conclusion ?? ''),
  (draft?.conclusion ?? '').slice(0, 60),
)
imStore.confirmRewrite()
const b3 = snapNames('B 回写后', 'tk-wh-s4-b')
ok('T3 · 进入 settling', b3.conv?.lifecycle === 'settling')
ok('T3 · 工作记录 done', b3.task?.status === 'done')
ok(
  'T3 · 回写后三名仍一致',
  b3.task?.title === b3.conv?.title &&
    (b3.jc?.matterTitle || b3.jc?.title) === b3.conv?.title,
  `task=${b3.task?.title} group=${b3.conv?.title} event=${b3.jc?.matterTitle}`,
)

console.log('\n—— T4 模拟冷静期到期 ——')
imStore.openMatterCase('tk-wh-s4-b')
imStore.simulateDissolveDue()
const b4 = snapNames('B 解散后', 'tk-wh-s4-b')
ok(
  'T4 · 已解散或冷静期后关闭',
  ['dissolved', 'closed', 'settled'].includes(b4.conv?.lifecycle ?? ''),
  `lifecycle=${b4.conv?.lifecycle}`,
)

console.log('\n—— 路径 A 对照（种子即为查结终态）——')
const a = snapNames('A', 'tk-wh-s4-a')
ok('A · 无群', !a.conv)
ok('A · 工作记录 done', a.task?.status === 'done')
ok(
  'A · 工作记录=事件=journey',
  a.task?.title === a.jc?.matterTitle && a.task?.title === a.jy?.matterTitle,
)
ok(
  'A · 档案标题一致',
  a.archTitles.every((t) => t === a.task?.title),
  a.archTitles.join('|'),
)

console.log('')
if (fails.length) {
  console.log(`FAIL · ${fails.length} 项体验缺口`)
  fails.forEach((f) => console.log(`  - ${f}`))
  process.exitCode = 1
} else {
  console.log('PASS · S4 UX 流程 / 三名一致')
}
