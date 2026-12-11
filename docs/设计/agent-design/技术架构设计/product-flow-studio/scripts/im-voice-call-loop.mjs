/**
 * 1v1 语音通话 + 摘要卡保留/丢弃闭环
 * 用法：cd product-flow-studio && npx vite-node scripts/im-voice-call-loop.mjs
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

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms))
}

console.log('Buddy v2 · 1v1 语音通话闭环\n')

imStore.selectConv('im-dm-zhao')
ok('单聊可发起通话', imStore.canStartVoiceCall.value === true)

imStore.selectConv('im-g-line4')
ok('群聊不可发起', imStore.canStartVoiceCall.value === false)

imStore.selectConv('im-dm-zhao')
imStore.startVoiceCall()
ok('进入振铃', imStore.voiceCall.value?.phase === 'ringing')
ok('对方是赵质检', imStore.voiceCall.value?.peerName === '赵质检')

await sleep(1600)
ok('已接通', imStore.voiceCall.value?.phase === 'connected')

await sleep(3200)
ok('有实时转写', (imStore.voiceCall.value?.lines.length ?? 0) >= 1)

const before = imStore.activeConv.value?.messages.length ?? 0
imStore.hangUpVoiceCall()
ok('挂断后无进行中通话', imStore.voiceCall.value == null)

const msgs = imStore.activeConv.value?.messages ?? []
const last = msgs[msgs.length - 1]
ok('写入摘要卡', msgs.length === before + 1 && last?.kind === 'voice_call_summary')
ok('摘要待确认保留', last?.callSummary?.pendingKeep === true)
ok('摘要有关键点', (last?.callSummary?.points.length ?? 0) > 0)

const id = last.id
imStore.keepCallSummary(id)
ok(
  '保留后仍在会话',
  imStore.activeConv.value?.messages.some((m) => m.id === id && m.callSummary?.pendingKeep === false),
)

// 再打一通测丢弃
imStore.startVoiceCall()
await sleep(1600)
await sleep(3000)
const before2 = imStore.activeConv.value?.messages.length ?? 0
imStore.hangUpVoiceCall()
const drop = imStore.activeConv.value?.messages.at(-1)
ok('第二通摘要待确认', drop?.kind === 'voice_call_summary' && drop.callSummary?.pendingKeep)
imStore.discardCallSummary(drop.id)
ok(
  '丢弃后消息移除',
  (imStore.activeConv.value?.messages.length ?? 0) === before2 &&
    !imStore.activeConv.value?.messages.some((m) => m.id === drop.id),
)

console.log('')
if (fails.length) {
  console.error(`FAIL · ${fails.length} 项\n` + fails.map((f) => `  - ${f}`).join('\n'))
  process.exit(1)
}
console.log('PASS · 语音通话闭环全部通过')
