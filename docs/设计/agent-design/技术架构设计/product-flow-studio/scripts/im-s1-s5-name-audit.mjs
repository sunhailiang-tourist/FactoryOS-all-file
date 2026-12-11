/**
 * S1/S2/S3/S5（+S4 对照）三名一致性与渐进性审计
 * 标准同 S4：工作记录 / 事件 / 群 应同词；未接受不该有群与结案档案
 */
import { imStore } from '../src/buddy/versions/v2/mock/im/store.ts'
import { v2Store } from '../src/buddy/versions/v2/mock/store.ts'

const rows = []
function note(scene, matterId, level, msg, detail = {}) {
  rows.push({ scene, matterId, level, msg, detail })
  const mark = level === 'OK' ? '✓' : level === 'WARN' ? '⚠' : '✗'
  console.log(`  ${mark} [${scene}] ${matterId} · ${msg}`)
  if (Object.keys(detail).length) console.log('     ', detail)
}

function task(id) {
  return v2Store.tasks.value.find((t) => t.id === id)
}
function suggestFor(matterId) {
  for (const th of v2Store.threads.value) {
    for (const m of th.messages) {
      if (m.collabSuggest?.matterId === matterId) return { th, msg: m, sug: m.collabSuggest }
    }
  }
  return null
}
function conv(matterId) {
  return imStore.conversations.value.find((c) => c.matterId === matterId && imStore.isAiPush(c))
}
function jc(matterId) {
  return imStore.matterCases.value.find((c) => c.matterId === matterId)
}
function jy(matterId) {
  return imStore.journeys.value.find((j) => j.matterId === matterId)
}
function archTitles(matterId) {
  return [
    ...new Set(imStore.archives.value.filter((a) => a.matterId === matterId).map((a) => a.matterTitle)),
  ]
}
function archActions(matterId) {
  return imStore.archives.value.filter((a) => a.matterId === matterId).map((a) => a.action)
}

function auditPendingCreate(scene, matterId, { expectNoGroup = true } = {}) {
  const t = task(matterId)
  const hit = suggestFor(matterId)
  const sug = hit?.sug
  const c = conv(matterId)
  const caseRow = jc(matterId)
  const journey = jy(matterId)

  if (!t) {
    note(scene, matterId, 'FAIL', '无工作记录')
    return
  }
  if (!sug) {
    note(scene, matterId, 'WARN', '助理无诊断卡（可能只走工作记录入口）', { task: t.title })
  }

  const names = {
    workRecord: t.title,
    sugMatter: sug?.matterTitle ?? '(无)',
    sugGroup: sug?.groupTitle ?? '(无 groupTitle)',
    event: caseRow?.matterTitle ?? caseRow?.title ?? '(无事件)',
    journey: journey?.matterTitle ?? '(无 journey)',
    groupNow: c?.title ?? '(无群)',
  }

  // 渐进：create 且未接受 → 不应有 AI 推动群
  if (expectNoGroup && sug?.actionMode === 'create') {
    if (c) note(scene, matterId, 'FAIL', '未接受却已有 AI 推动群', names)
    else note(scene, matterId, 'OK', '未接受无群（渐进 OK）')
  }

  // 三名：工作记录 = 诊断 matterTitle = 将建群名
  if (sug) {
    const aligned =
      t.title === sug.matterTitle &&
      (!sug.groupTitle || sug.groupTitle === sug.matterTitle || sug.groupTitle === t.title)
    if (aligned) {
      note(scene, matterId, 'OK', '接受前三名同词', names)
    } else {
      note(scene, matterId, 'FAIL', '接受前名称分裂（点接受后会跳变）', names)
    }
  }

  // 事件名应跟工作记录（未建群阶段）
  if (caseRow && (caseRow.matterTitle || caseRow.title) !== t.title) {
    note(scene, matterId, 'FAIL', '事件名 ≠ 工作记录名', {
      workRecord: t.title,
      event: caseRow.matterTitle || caseRow.title,
    })
  } else if (caseRow) {
    note(scene, matterId, 'OK', '事件名 = 工作记录名')
  }

  if (journey && journey.matterTitle !== t.title) {
    note(scene, matterId, 'FAIL', 'journey 名 ≠ 工作记录名', {
      workRecord: t.title,
      journey: journey.matterTitle,
    })
  }
}

function auditSeededGroup(scene, matterId) {
  const t = task(matterId)
  const c = conv(matterId)
  const caseRow = jc(matterId)
  const journey = jy(matterId)
  const arches = archTitles(matterId)
  const actions = archActions(matterId)
  const hit = suggestFor(matterId)
  const sug = hit?.sug

  if (!c) {
    note(scene, matterId, 'WARN', '期望已有群但找不到 AI 推动群', { task: t?.title })
    return
  }

  const names = {
    workRecord: t?.title,
    group: c.title,
    groupMatter: c.matterTitle,
    event: caseRow?.matterTitle ?? caseRow?.title,
    journey: journey?.matterTitle,
    sugMatter: sug?.matterTitle,
    sugGroup: sug?.groupTitle,
    archTitles: arches,
  }

  const triad =
    t?.title === c.title && c.title === (c.matterTitle || c.title)
  if (triad) note(scene, matterId, 'OK', '已建群：工作记录=群名=matterTitle', names)
  else note(scene, matterId, 'FAIL', '已建群：工作记录/群/matterTitle 不一致', names)

  if (caseRow && (caseRow.matterTitle || caseRow.title) !== c.title) {
    note(scene, matterId, 'FAIL', '事件名 ≠ 群名', names)
  }
  if (journey && journey.matterTitle !== c.title) {
    note(scene, matterId, 'FAIL', 'journey ≠ 群名', {
      journey: journey.matterTitle,
      group: c.title,
    })
  }
  if (journey?.convTitle && journey.convTitle !== c.title) {
    note(scene, matterId, 'FAIL', 'journey.convTitle ≠ 群名', {
      journeyConvTitle: journey.convTitle,
      group: c.title,
    })
  }
  if (arches.length && !arches.every((x) => x === c.title)) {
    note(scene, matterId, 'FAIL', '档案标题混用多名', { archTitles: arches, group: c.title })
  } else if (arches.length) {
    note(scene, matterId, 'OK', '档案标题与群名一致')
  }

  // 助理回群卡若仍写旧 matterTitle
  if (sug && sug.matterTitle && sug.matterTitle !== c.title && sug.matterTitle !== t?.title) {
    note(scene, matterId, 'FAIL', '助理卡 matterTitle 与群/工作记录双脱节', names)
  } else if (sug && sug.matterTitle !== c.title) {
    note(scene, matterId, 'FAIL', '助理卡 matterTitle ≠ 群名（回群观测混乱）', names)
  }

  // 群内 task_card 标题
  const cards = (c.messages || []).filter((m) => m.kind === 'task_card')
  const badCards = cards.filter((m) => m.matterTitle && m.matterTitle !== c.title)
  if (badCards.length) {
    note(scene, matterId, 'FAIL', '群内任务卡标题 ≠ 群名', {
      group: c.title,
      cardTitles: [...new Set(badCards.map((m) => m.matterTitle))],
    })
  }

  // 种子群内消息里残留旧 matterTitle（andon/task）
  const msgTitles = [
    ...new Set(
      (c.messages || [])
        .map((m) => m.matterTitle)
        .filter((x) => x && x !== c.title),
    ),
  ]
  if (msgTitles.length) {
    note(scene, matterId, 'FAIL', '群内消息 matterTitle 残留旧名', {
      group: c.title,
      leftovers: msgTitles,
      actions: actions.slice(0, 8),
    })
  }
}

console.log('Buddy v2 · S1/S2/S3/S5 三名 + 渐进审计（对照 S4）\n')

console.log('—— S1 卡点（待接受建群）——')
auditPendingCreate('S1', 'tk-wh-01')
auditPendingCreate('S1', 'tk-wh-05')

console.log('\n—— S2 Andon ——')
auditPendingCreate('S2', 'tk-ws-02') // 线体 3 待建群
auditSeededGroup('S2', 'tk-ws-07') // 四号线已建
auditSeededGroup('S2', 'tk-ws-08')
auditSeededGroup('S2', 'tk-ws-09')
auditSeededGroup('S2', 'tk-ws-10')

console.log('\n—— S3 汇报质疑 ——')
auditPendingCreate('S3', 'tk-wh-s3-b') // 待对质
// S3-A 查结无群
{
  const t = task('tk-wh-s3-a')
  const c = conv('tk-wh-s3-a')
  const caseRow = jc('tk-wh-s3-a')
  if (c) note('S3', 'tk-wh-s3-a', 'FAIL', '路径 A 不应有群', { group: c.title })
  else note('S3', 'tk-wh-s3-a', 'OK', '路径 A 无群')
  if (t && caseRow && (caseRow.matterTitle || caseRow.title) === t.title) {
    note('S3', 'tk-wh-s3-a', 'OK', '路径 A 工作记录=事件', { title: t.title })
  } else {
    note('S3', 'tk-wh-s3-a', 'FAIL', '路径 A 工作记录≠事件', {
      work: t?.title,
      event: caseRow?.matterTitle,
    })
  }
}

console.log('\n—— S4 对照（应已对齐）——')
auditPendingCreate('S4', 'tk-wh-s4-b')
{
  const t = task('tk-wh-s4-a')
  const c = conv('tk-wh-s4-a')
  if (!c && t?.title === jc('tk-wh-s4-a')?.matterTitle) {
    note('S4', 'tk-wh-s4-a', 'OK', '路径 A 无群且三名同词', { title: t.title })
  }
}

console.log('\n—— S5 冷静期 / 结案群 ——')
auditSeededGroup('S5', 'tk-wh-06') // 容器回收冷静期
auditSeededGroup('S5', 'tk-wh-02') // 出库已结案（若有群）
auditSeededGroup('S5', 'tk-ws-03') // 质检结案
auditSeededGroup('S5', 'tk-wh-04') // 退货

console.log('\n—— 汇总 ——')
const fail = rows.filter((r) => r.level === 'FAIL')
const warn = rows.filter((r) => r.level === 'WARN')
const ok = rows.filter((r) => r.level === 'OK')
console.log(`OK ${ok.length} · WARN ${warn.length} · FAIL ${fail.length}`)

// 按场景归并混乱项
const byScene = {}
for (const r of fail) {
  byScene[r.scene] = byScene[r.scene] || []
  byScene[r.scene].push(`${r.matterId}: ${r.msg}`)
}
console.log('\n混乱项（FAIL）按场景：')
for (const s of ['S1', 'S2', 'S3', 'S4', 'S5']) {
  const list = byScene[s] || []
  if (!list.length) console.log(`  ${s}: 无（本审计范围内）`)
  else {
    console.log(`  ${s}:`)
    list.forEach((x) => console.log(`    - ${x}`))
  }
}

if (fail.length) process.exitCode = 1
else console.log('\nPASS · 本审计范围内无三名/渐进 FAIL')
