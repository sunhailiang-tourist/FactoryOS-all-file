/**
 * IM 治理 · 事件档案（以事项为中心）自测
 * 用法：cd product-flow-studio && npx vite-node scripts/im-matter-archive.mjs
 */
import { imStore } from '../src/buddy/versions/v2/mock/im/store.ts'

const fails = []
function ok(name, cond, detail = '') {
  if (cond) console.log(`  ✓ ${name}`)
  else {
    fails.push(name + (detail ? ` · ${detail}` : ''))
    console.log(`  ✗ ${name}${detail ? ` · ${detail}` : ''}`)
  }
}

console.log('Buddy v2 · 事件档案（事项中心）\n')

const cases = imStore.matterCases.value
ok('至少有 3 个事件（A-17 / 出库 / RMA / 线体）', cases.length >= 3, `n=${cases.length}`)
ok(
  '每条含类型·状态·卡点',
  cases.every((c) => c.caseType && c.status && c.bottleneck),
)

const a17 = cases.find((c) => c.matterId === 'tk-wh-01')
ok('A-17 为审批卡点', a17?.caseType === '审批卡点', a17?.caseType)
ok('A-17 进行中或已办结（视演示态）', !!a17 && ['进行中', '已办结', '超时异常'].includes(a17.status))

const rma = cases.find((c) => c.matterId === 'tk-wh-04')
ok('RMA 为退货异常 + 超时异常', rma?.caseType === '退货异常' && rma?.status === '超时异常')

const so = cases.find((c) => c.matterId === 'tk-wh-02')
ok('SO-8841 已办结', so?.status === '已办结', so?.status)

const line = cases.find((c) => c.matterId === 'tk-ws-02')
ok('线体3 为产线异常', line?.caseType === '产线异常', line?.caseType)
ok(
  '线体3 尚未建群，标题仍是工作记录名',
  !line?.convId && line?.matterTitle === '二号线异常 · AI推动',
  line?.matterTitle,
)
ok(
  '工作记录名仍可对照',
  line?.workRecordTitle === '二号线异常 · AI推动',
  line?.workRecordTitle,
)

const line5 = cases.find((c) => c.matterId === 'tk-ws-08')
ok(
  '五号线事件名=群名',
  line5?.matterTitle === '五号线异常 · AI推动',
  line5?.matterTitle,
)
ok(
  '五号线工作记录名=群名',
  line5?.workRecordTitle === '五号线异常 · AI推动',
  line5?.workRecordTitle,
)

// 排序：超时优先
ok(
  '超时异常排在前面',
  cases[0]?.status === '超时异常' || !cases.some((c) => c.status === '超时异常'),
)

imStore.setMatterCaseStatusFilter('超时异常')
ok(
  '按状态筛超时',
  imStore.filteredMatterCases.value.every((c) => c.status === '超时异常') &&
    imStore.filteredMatterCases.value.length >= 1,
)
imStore.setMatterCaseStatusFilter('全部')

imStore.setMatterCaseTypeFilter('审批卡点')
ok(
  '按类型筛审批卡点',
  imStore.filteredMatterCases.value.every((c) => c.caseType === '审批卡点'),
)
imStore.setMatterCaseTypeFilter('全部')

imStore.matterCaseQuery.value = 'RMA'
ok(
  '搜索 RMA 命中退货',
  imStore.filteredMatterCases.value.some((c) => c.matterId === 'tk-wh-04'),
)
imStore.matterCaseQuery.value = ''

imStore.openMatterCase('tk-wh-02')
ok('点进 SO-8841 详情', imStore.selectedMatterCase.value?.matterId === 'tk-wh-02')
ok(
  '详情含动作流水',
  imStore.selectedMatterActions.value.length >= 3,
  `n=${imStore.selectedMatterActions.value.length}`,
)
ok(
  '详情一眼字段齐（类型状态卡点涉事人）',
  !!imStore.selectedMatterCase.value?.caseType &&
    !!imStore.selectedMatterCase.value?.status &&
    !!imStore.selectedMatterCase.value?.bottleneckTags?.length &&
    (imStore.selectedMatterCase.value?.stakeholders?.length ?? 0) > 0,
)
imStore.closeMatterCase()
ok('返回列表', !imStore.selectedMatterId.value)

const st = imStore.matterCaseStats.value
ok('统计口径合计', st.total === st.open + st.abnormal + st.closed, JSON.stringify(st))

console.log('')
if (fails.length) {
  console.error(`FAIL · ${fails.length} 项\n` + fails.map((f) => `  - ${f}`).join('\n'))
  process.exit(1)
}
console.log('PASS · 事件档案事项中心闭环')
process.exit(0)
