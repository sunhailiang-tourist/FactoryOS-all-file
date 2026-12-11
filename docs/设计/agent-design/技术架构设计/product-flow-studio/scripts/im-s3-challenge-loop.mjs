/**
 * S3 · 汇报质疑：助理内结不建群 + 对质群无 Andon + 回写进 Demo S5
 * 用法：cd product-flow-studio && ./node_modules/.bin/vite-node scripts/im-s3-challenge-loop.mjs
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

function conv(id) {
  return imStore.conversations.value.find((c) => c.id === id)
}

console.log('Buddy v2 · S3 汇报质疑闭环\n')

const taskA = v2Store.tasks.value.find((t) => t.id === 'tk-wh-s3-a')
const taskB = v2Store.tasks.value.find((t) => t.id === 'tk-wh-s3-b')
const th = v2Store.threads.value.find((t) => t.id === 'th-wh-rate')
ok('路径 A 工作记录已办结', taskA?.status === 'done')
ok('路径 A 无 AI 推动群', !imStore.conversations.value.some((c) => c.matterId === 'tk-wh-s3-a' && imStore.isAiPush(c)))
ok(
  '路径 A 档案非瞒报',
  imStore.archives.value.some(
    (a) => a.matterId === 'tk-wh-s3-a' && a.action === '结论回写' && /非瞒报/.test(a.result),
  ),
)
ok(
  '路径 A 诊断无建群 CTA',
  th?.messages.find((m) => m.id === 'm-rt-a-dx') && !th.messages.find((m) => m.id === 'm-rt-a-dx')?.collabSuggest,
)

const dxB = th?.messages.find((m) => m.id === 'm-rt-b-dx')
ok('路径 B 种子未预建群', !conv('im-g-rate'))
ok('路径 B 事项尚无推动群', !imStore.findExistingByMatter('tk-wh-s3-b'))
ok(
  '路径 B 诊断卡为建群建议',
  dxB?.collabSuggest?.actionMode === 'create' && !dxB.collabSuggest.returnConvId,
)
ok('路径 B 无「已回群」同步', !th?.messages.some((m) => m.id === 'm-rt-b-sync'))
ok(
  '路径 B 事件类型汇报质疑',
  imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s3-b')?.caseType === '汇报质疑',
)
ok(
  '路径 A 事件已办结无群',
  imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s3-a')?.status === '已办结' &&
    !imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s3-a')?.convId,
)

imStore.meId.value = 'c-zhang'
v2Store.actOnCollabSuggest(dxB.collabSuggest)
const rate = imStore.conversations.value.find((c) => c.matterId === 'tk-wh-s3-b' && imStore.isAiPush(c))
ok('路径 B 接受建议后才有对质群', !!rate && rate.lifecycle === 'open')
ok('路径 B 绑 tk-wh-s3-b', rate?.matterId === 'tk-wh-s3-b')
ok('路径 B 无异常卡', !imStore.findAndon(rate))
ok(
  '路径 B 有任务卡三键',
  imStore.canMatterCardActions(rate, imStore.liveTaskCard(rate)),
)
ok('路径 B 含质检与仓管', rate?.memberIds.includes('c-zhao') && rate?.memberIds.includes('c-zhang'))
ok('路径 B 开场含跨域告警或 @质检', (rate?.messages.find((m) => m.kind === 'ai_open')?.mentionIds ?? []).includes('c-zhao'))
ok('路径 B 开场写明已接受建议', /已接受建议/.test(rate?.messages.find((m) => m.kind === 'ai_open')?.text ?? ''))
ok('路径 B 群内有对质拆分', (rate?.messages ?? []).some((m) => /对质拆分/.test(m.text)))
ok('路径 B 由 AI 先催办', (rate?.messages ?? []).some((m) => /主持催办/.test(m.text)))
ok(
  '路径 B 无认领键',
  !(rate?.messages ?? []).some((m) => m.kind === 'andon_card'),
)
ok(
  '路径 B 回助理应变回群',
  imStore.resolveCollabSuggest(dxB.collabSuggest).actionMode === 'return' &&
    imStore.resolveCollabSuggest(dxB.collabSuggest).returnConvId === rate.id,
)
ok(
  '路径 B 治理已绑群',
  imStore.matterCases.value.find((c) => c.matterId === 'tk-wh-s3-b')?.convId === rate.id,
)
ok(
  '路径 B 工作记录名=群名',
  taskB?.title === rate.title && rate.matterTitle === rate.title,
)

imStore.selectConv(rate.id)
imStore.recordAction('归档')
ok(
  '路径 B 未回写不能散',
  !imStore.closeConfirm.value && rate.lifecycle === 'open',
)

imStore.openRewritePreview()
if (imStore.rewritePreview.value) {
  imStore.rewritePreview.value.conclusion =
    '抽检窗口与过账窗口对齐后完成率按 88% 披露；考核引用本条档案，不按 96% 报奖。'
}
imStore.confirmRewrite()
ok('路径 B 回写进入冷静期', rate.lifecycle === 'settling')
ok('路径 B 工作记录 done', v2Store.tasks.value.find((t) => t.id === 'tk-wh-s3-b')?.status === 'done')

const mid = `tk-s3-dyn-${Date.now()}`
v2Store.tasks.value.push({
  id: mid,
  title: '完成率缺口 · 动态对质',
  intent: 'S3',
  status: 'waiting_user',
  initiator: '张仓管',
  assigneeRole: 'warehouse',
  dept: '仓储中心',
  sessionId: 'th-wh-rate',
  evidence: '动态',
  updatedAt: Date.now(),
})
imStore.meId.value = 'c-zhang'
const nid = imStore.startFromSuggest(
  {
    matterId: mid,
    matterTitle: '完成率缺口 · 动态对质',
    diagnosis: '抽检与过账分歧，不能代判。',
    question: '@赵质检 批次？@张仓管 窗口？',
    stakeholderIds: ['c-zhao'],
    preferredKind: 'group',
    scene: 'challenge',
    assistantThreadId: 'th-wh-rate',
  },
  'warehouse',
)
const neu = imStore.conversations.value.find((c) => c.id === nid)
ok('动态 challenge 创建推动群', !!neu && imStore.isAiPush(neu))
ok('动态 challenge 无异常卡', !neu?.messages.some((m) => m.kind === 'andon_card'))
ok('动态 challenge 有任务卡', neu?.messages.some((m) => m.kind === 'task_card'))
ok(
  '动态任务卡为待对质',
  neu?.messages.find((m) => m.kind === 'task_card')?.matterStatus?.includes('待对质'),
)

ok('旁路 RMA 无异常卡', !imStore.findAndon(conv('im-g-rma-timeout')))
ok('旁路四号线有异常卡', !!imStore.findAndon(conv('im-g-line4')))

console.log('')
if (fails.length) {
  console.error(`FAIL · ${fails.length} 项\n` + fails.map((f) => `  - ${f}`).join('\n'))
  process.exit(1)
}
console.log('PASS · S3 汇报质疑 Mock 闭环')
process.exit(0)
