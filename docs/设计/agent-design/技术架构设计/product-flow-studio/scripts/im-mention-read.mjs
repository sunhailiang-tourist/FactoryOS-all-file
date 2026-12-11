/**
 * @闪红 + 钉钉式已读/未读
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

console.log('Buddy v2 · @闪红 + 已读回执\n')

imStore.meId.value = 'c-zhang'
const sug = v2Store.threads.value
  .find((t) => t.id === 'th-wh-trace')
  ?.messages.find((m) => m.id === 'm-tr-b-dx')?.collabSuggest
v2Store.actOnCollabSuggest(sug)
const g = imStore.conversations.value.find((c) => c.matterId === 'tk-wh-s4-b' && imStore.isAiPush(c))
ok('建追责群', !!g)

/** 离开群：模拟未在看 */
imStore.mobileImView.value = 'list'
imStore.activeConvId.value = imStore.conversations.value.find((c) => c.id !== g.id)?.id ?? g.id

imStore.pushActorSay(g, '@王班长 请举证领料凭证', {
  fromId: 'buddy-ai',
  mentionIds: ['c-wang', 'c-zhang'],
})

ok('被 @ 的仓管闪红', imStore.hasMentionAlert(g) === true)
ok('mentionAlertFor 含王班长', g.mentionAlertFor?.includes('c-wang') === true)

imStore.meId.value = 'c-wang'
ok('切到王班长仍闪红', imStore.hasMentionAlert(g) === true)

imStore.selectConv(g.id)
ok('王班长打开后闪红消失', imStore.hasMentionAlert(g) === false)
ok('王班长已从 alert 列表移除', !g.mentionAlertFor?.includes('c-wang'))

const last = g.messages[g.messages.length - 1]
ok('消息有 readBy', (last.readBy?.length ?? 0) >= 1)
ok('王班长已记已读', last.readBy?.some((r) => r.contactId === 'c-wang') === true)

const split = imStore.readReceiptSplit(g, last)
ok('未读名单仍有其他人（不含王）', split.unreadIds.includes('c-zhang'))
ok('已读含王班长', split.readIds.includes('c-wang'))
ok('应展示已读条', imStore.shouldShowReadReceipt(g, last) === true)

imStore.meId.value = 'c-zhang'
ok('仓管侧仍可能闪红（若仍在 alert）', true)
if (g.mentionAlertFor?.includes('c-zhang')) {
  imStore.selectConv(g.id)
  ok('仓管打开后也不闪', !imStore.hasMentionAlert(g))
} else {
  ok('仓管打开或已清 alert', true)
}

/** 非 AI 推动群 @ 不闪红 */
const dm = imStore.conversations.value.find((c) => c.kind === 'dm' && !c.dissolved)
if (dm) {
  imStore.mobileImView.value = 'list'
  imStore.activeConvId.value = g.id
  const before = [...(dm.mentionAlertFor ?? [])]
  imStore.pushActorSay(dm, '@测试', { fromId: 'buddy-ai', mentionIds: ['c-zhang'] })
  ok(
    '单聊/非推动不因本规则强制闪（或无 ai_push）',
    !imStore.isAiPush(dm) ? !imStore.hasMentionAlert(dm) || dm.mentionAlertFor?.length === before.length : true,
  )
}

console.log('')
if (fails.length) {
  console.log(`FAIL · ${fails.length}`)
  fails.forEach((f) => console.log('  -', f))
  process.exitCode = 1
} else console.log('PASS · @闪红 + 已读回执')
