/**
 * 管理端模拟转派超时 → PC/手机聊天订阅必须立刻看到新消息（不切群）。
 * 用法：cd product-flow-studio && ./node_modules/.bin/vite-node scripts/im-admin-sim-ui-sync.mjs
 */
import { nextTick, watch } from 'vue'
import { imStore as fromStore } from '../src/buddy/versions/v2/mock/im/store.ts'
import { imStore as fromIndex } from '../src/buddy/versions/v2/mock/im/index.ts'
import { useImLive } from '../src/buddy/versions/v2/mock/im/use-im-live.ts'

const fails = []
function ok(name, cond, detail = '') {
  if (cond) console.log(`  ✓ ${name}`)
  else {
    fails.push(name + (detail ? ` · ${detail}` : ''))
    console.log(`  ✗ ${name}${detail ? ` · ${detail}` : ''}`)
  }
}

console.log('Buddy v2 · 管理端模拟 → 聊天窗订阅同步\n')

ok('index 与 store 是同一份 imStore', fromIndex === fromStore)

const imStore = fromStore
imStore.selectConv('im-g-line5')
ok('当前打开五号线', imStore.activeConvId.value === 'im-g-line5')

const { liveMessages, visibleConversations } = useImLive()
let liveFires = 0
let listFires = 0
watch(
  () => liveMessages.value.length,
  () => {
    liveFires += 1
  },
  { flush: 'sync' },
)
watch(
  () => visibleConversations.value.map((c) => c.previewHint).join('|'),
  () => {
    listFires += 1
  },
  { flush: 'sync' },
)

const beforeLen = liveMessages.value.length
const beforeRev = imStore.imUiRev.value
ok(
  '模拟前没有主持超时警告',
  !liveMessages.value.some((m) => m.kind === 'text' && /行政警告/.test(m.text)),
)

imStore.openMatterCase('tk-ws-08')
ok('详情对准五号线事项', imStore.selectedMatterId.value === 'tk-ws-08')
ok('可模拟转派超时', imStore.adminEventSim.value.reassignTimeout.ok)

const simOk = imStore.simulateReassignTimeout()
ok('模拟返回成功', simOk === true)
ok('模拟后仍停在五号线（不跳群）', imStore.activeConvId.value === 'im-g-line5', imStore.activeConvId.value)

await nextTick()
await nextTick()

ok('界面版本号增加', imStore.imUiRev.value > beforeRev, String(imStore.imUiRev.value))
ok(
  '聊天订阅条数增加',
  liveMessages.value.length > beforeLen,
  `${beforeLen} → ${liveMessages.value.length}`,
)
ok(
  '聊天订阅出现主持行政警告',
  liveMessages.value.some(
    (m) => m.kind === 'text' && m.fromId === 'buddy-ai' && /行政警告/.test(m.text),
  ),
)
ok(
  '聊天订阅出现重发异常卡',
  liveMessages.value.filter((m) => m.kind === 'andon_card').length >= 2,
)
ok('liveMessages watch 已触发', liveFires >= 1, String(liveFires))
ok('会话列表 watch 已触发', listFires >= 1, String(listFires))

const line5 = visibleConversations.value.find((c) => c.id === 'im-g-line5')
ok('列表仍有五号线', !!line5)
ok(
  '列表预览已不是待接应卡',
  !/待对方确认/.test(line5?.messages.at(-1)?.text ?? '') &&
    (line5?.messages.some((m) => /行政警告/.test(m.text)) ?? false),
)

const peerConvs = JSON.parse(JSON.stringify(imStore.conversations.value))
const peerL5 = peerConvs.find((c) => c.id === 'im-g-line5')
peerL5.messages.push({
  id: 'peer-probe',
  convId: 'im-g-line5',
  kind: 'text',
  fromId: 'buddy-ai',
  text: '跨窗同步探针',
  at: Date.now(),
})
imStore.applyImSync({
  tabId: 'peer-tab',
  conversations: peerConvs,
  archives: JSON.parse(JSON.stringify(imStore.archives.value)),
  journeys: JSON.parse(JSON.stringify(imStore.journeys.value)),
})
ok(
  '另一窗口 apply 后当前聊天立刻有探针',
  liveMessages.value.some((m) => m.id === 'peer-probe'),
)

if (fails.length) {
  console.log(`\nFAIL · ${fails.length}`)
  process.exit(1)
}
console.log('\nPASS · 管理端模拟 → 聊天窗订阅同步')
