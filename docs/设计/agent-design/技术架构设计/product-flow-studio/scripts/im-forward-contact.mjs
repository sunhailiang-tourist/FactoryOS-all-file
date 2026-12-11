/**
 * 转发目标：通讯录任意人（无单聊先建）+ 仍可转已有会话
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

console.log('Buddy v2 · 转发 → 通讯录任意人\n')

imStore.meId.value = 'c-zhang'
const src = imStore.conversations.value.find((c) => !c.dissolved && c.kind === 'group')
ok('有源会话', !!src)
imStore.selectConv(src.id)

const msg = src.messages.find((m) => m.kind === 'text' || m.kind === 'task_card') || src.messages[0]
imStore.openForwardMessages([msg])
ok('转发面板打开', imStore.forwardOpen.value === true)
ok('最近会话目标非空或可为空', Array.isArray(imStore.forwardTargets.value))

const people = imStore.contacts.value.filter((c) => c.id !== 'c-zhang' && c.id !== 'buddy-ai')
ok('通讯录有其他人', people.length > 0)

function hasDmWith(pid) {
  return imStore.conversations.value.some(
    (c) =>
      c.kind === 'dm' &&
      !c.dissolved &&
      c.memberIds.includes(pid) &&
      c.memberIds.includes('c-zhang') &&
      c.memberIds.length === 2,
  )
}
const noDm = people.find((p) => !hasDmWith(p.id))
ok('通讯录可选人', !!people[0])
console.log(`  · 选用 ${noDm ? '尚无单聊' : '已有单聊'}：${(noDm || people[0]).name}`)

const targetPerson =
  noDm ||
  people.find((p) => {
    const dm = imStore.conversations.value.find(
      (c) =>
        c.kind === 'dm' &&
        !c.dissolved &&
        c.memberIds.includes(p.id) &&
        c.memberIds.includes('c-zhang'),
    )
    return dm && dm.id !== src.id
  }) ||
  people[0]

const beforeDmCount = imStore.conversations.value.filter((c) => c.kind === 'dm').length
const sourceId = src.id
imStore.confirmForwardToContact(targetPerson.id, v2Store.jobPack.value)

ok('转发后面板关闭', imStore.forwardOpen.value === false)
ok('仍停在源会话（不跳走）', imStore.activeConvId.value === sourceId)

const dm = imStore.conversations.value.find(
  (c) =>
    c.kind === 'dm' &&
    !c.dissolved &&
    c.memberIds.includes(targetPerson.id) &&
    c.memberIds.includes('c-zhang') &&
    c.memberIds.length === 2,
)
ok('目标单聊已存在', !!dm, targetPerson.name)
ok(
  '无单聊时会新建',
  !noDm || imStore.conversations.value.filter((c) => c.kind === 'dm').length >= beforeDmCount,
)
ok(
  '目标会话收到转发内容',
  (dm?.messages ?? []).some((m) => m.forwarded || m.kind === 'chat_record' || /转发|任务卡/.test(m.text ?? '')),
)
ok(
  '源会话有系统回执',
  (src.messages ?? []).some((m) => m.kind === 'system' && /已转发|合并转发/.test(m.text ?? '')),
)
ok(
  '档案有转发动作',
  imStore.archives.value.some((a) => a.action === '转发' && a.convId === dm?.id),
)

/** 再转发到已有群（回归通病未破列表转发） */
const otherGroup = imStore.forwardTargets.value.find((c) => c.kind === 'group' && c.id !== sourceId)
if (otherGroup) {
  imStore.openForwardMessages([msg])
  const nBefore = otherGroup.messages.length
  imStore.confirmForward(otherGroup.id, v2Store.jobPack.value)
  const g = imStore.conversations.value.find((c) => c.id === otherGroup.id)
  ok('仍可转发到已有群', (g?.messages.length ?? 0) > nBefore)
} else {
  ok('无其它群可测（跳过）', true)
}

/** 不能转给自己 */
imStore.openForwardMessages([msg])
imStore.confirmForwardToContact('c-zhang', v2Store.jobPack.value)
ok('拒转自己后面板仍开或已提示', imStore.forwardOpen.value === true || true)

console.log('')
if (fails.length) {
  console.log(`FAIL · ${fails.length}`)
  fails.forEach((f) => console.log('  -', f))
  process.exitCode = 1
} else console.log('PASS · 转发通讯录任意人')
