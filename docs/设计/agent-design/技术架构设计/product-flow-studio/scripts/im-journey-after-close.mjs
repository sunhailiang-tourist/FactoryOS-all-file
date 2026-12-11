/**
 * 办结 → 行程落档 → 事件档案可见
 */
import { imStore } from '../src/buddy/versions/v2/mock/im/store.ts'
import { v2Store } from '../src/buddy/versions/v2/mock/store.ts'

const dx = v2Store.threads.value.find((th) => th.id === 'th-wh-inbound')?.messages.find((m) => m.id === 'm-in-6')
imStore.meId.value = 'c-zhang'
v2Store.actOnCollabSuggest(dx.collabSuggest)
imStore.selectConv(imStore.findExistingByMatter('tk-wh-01').id)
const before = imStore.journeys.value.find((j) => j.matterId === 'tk-wh-01')
console.log('before closedAt', before?.closedAt ?? null)

imStore.openRewritePreview()
if (imStore.rewritePreview.value) imStore.rewritePreview.value.conclusion = '联调办结结论'
imStore.confirmRewrite()
imStore.openCloseConfirm('suggest')
imStore.confirmCloseAndDissolve()

const after = imStore.journeys.value.find((j) => j.matterId === 'tk-wh-01')
imStore.openMatterCase('tk-wh-01')
const jy = imStore.selectedMatterJourney.value
const c = imStore.selectedMatterCase.value

const ok =
  !!after?.closedAt &&
  after.level === 'normal' &&
  after.conclusion.includes('联调办结') &&
  c?.status === '已办结' &&
  !!jy?.closedAt

console.log('after', {
  closedAt: !!after?.closedAt,
  level: after?.level,
  conclusion: after?.conclusion,
  caseStatus: c?.status,
  detailJourney: !!jy?.closedAt,
})
console.log(ok ? 'PASS · 办结→行程→事件档案已打通' : 'FAIL')
process.exit(ok ? 0 : 1)
