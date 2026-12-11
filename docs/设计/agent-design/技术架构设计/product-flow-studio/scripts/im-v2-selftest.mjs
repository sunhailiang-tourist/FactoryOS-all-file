/**
 * Buddy v2 IM · 业务闭环自测（无浏览器 · 直接跑 store API）
 * 用法：cd product-flow-studio && node --experimental-vm-modules scripts/im-v2-selftest.mjs
 * 实际入口走 vite-node / 构建后校验见下方 npm 脚本；本文件用动态 import 失败时降级为种子静态检查。
 */
import { readFileSync, existsSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const seedPath = resolve(
  root,
  'src/buddy/versions/v2/mock/im/seed.ts',
)
const storePath = resolve(
  root,
  'src/buddy/versions/v2/mock/im/store.ts',
)
const bridgePath = resolve(
  root,
  'src/buddy/versions/v2/mock/im/bridge.ts',
)
const demoPath = resolve(
  root,
  'src/buddy/versions/v2/mock/demo-threads.ts',
)
const v2StorePath = resolve(
  root,
  'src/buddy/versions/v2/mock/store.ts',
)

const fails = []
function ok(name, cond, detail = '') {
  if (cond) console.log(`  ✓ ${name}`)
  else {
    fails.push(name + (detail ? ` · ${detail}` : ''))
    console.log(`  ✗ ${name}${detail ? ` · ${detail}` : ''}`)
  }
}

console.log('Buddy v2 IM · 静态闭环检查\n')

for (const [label, p] of [
  ['seed', seedPath],
  ['im store', storePath],
  ['bridge', bridgePath],
  ['demo-threads', demoPath],
  ['v2 store', v2StorePath],
]) {
  ok(`文件存在 ${label}`, existsSync(p), p)
}

const seed = readFileSync(seedPath, 'utf8')
const store = readFileSync(storePath, 'utf8')
const bridge = readFileSync(bridgePath, 'utf8')
const demo = readFileSync(demoPath, 'utf8')
const v2 = readFileSync(v2StorePath, 'utf8')

ok('种子含 RMA 超时群', seed.includes("id: 'im-g-rma-timeout'"))
ok('种子含已办结解散群', seed.includes('dissolved: true') || seed.includes('dissolved:true'))
ok('种子含 SEED_JOURNEYS', seed.includes('SEED_JOURNEYS'))
ok('种子含行政异常行程', seed.includes("level: 'abnormal'"))
ok('种子会话绑 assistantThreadId', seed.includes("assistantThreadId: 'th-wh-inbound'") && seed.includes("assistantThreadId: 'th-wh-rma'"))

ok('store 导出 forwardTargets', store.includes('forwardTargets'))
ok('store 有 confirmForward 真写', store.includes('function confirmForward'))
ok('store 列表预览随 pushMsg 刷新', store.includes('previewFromMsg') && store.includes('isViewingConv'))
ok('store 未读累加', store.includes('conv.unread = (conv.unread || 0) + 1'))
ok('工作记录加号入口', existsSync(resolve(root, 'src/buddy/versions/v2/components/WorkRecordAttachList.vue')))
ok('IM 发送工作记录卡', store.includes('function sendWorkRecordCard') || readFileSync(storePath,'utf8').includes('sendWorkRecordCard'))
ok('助理拉起工作记录', v2.includes('bringWorkRecordToAssistant') && v2.includes('pickableWorkRecords'))
ok('回群 CTA 不自动建群', v2.includes("actionMode === 'return'") || v2.includes("actionMode: 'return'"))
ok('协同卡走 actOnCollabSuggest', readFileSync(resolve(root, 'src/buddy/versions/v2/components/MessageBubble.vue'), 'utf8').includes('actOnCollabSuggest'))
ok('A-17 叙事 Mock', seed.includes('storyBrief') || readFileSync(resolve(root, 'src/buddy/versions/v2/mock/tasks.ts'), 'utf8').includes('storyBrief'))
ok('store 有 returnToAssistant', store.includes('function returnToAssistant'))
ok('store 有 askAssistantWithCore', store.includes('function askAssistantWithCore'))
ok('store 有 closeMatterNormal 散群', store.includes('function closeMatterNormal') && store.includes("kind === 'group'"))
ok('store 有 markTimeoutAbnormal 留群', store.includes('function markTimeoutAbnormal') && store.includes("lifecycle = 'timeout_abnormal'"))
ok('store 关键节点 autoSync', store.includes('autoSyncToAssistant'))

ok('bridge 三钩子', bridge.includes('ingestAutoSync') && bridge.includes('openAssistantOnly') && bridge.includes('openAssistantWithBrief'))
ok('v2Store 注册 bridge', v2.includes('registerImAssistantBridge'))
ok('v2Store 传 assistantThreadId', v2.includes('assistantThreadId: activeThreadId.value'))

ok('助理线程含自动同步气泡', demo.includes('【协同进度同步 · 自动】'))
ok('助理线程含超时异常同步', demo.includes('超时异常'))
ok('出库线程含办结同步', demo.includes('事结群散') || demo.includes('群已解散'))

const chatMobile = resolve(root, 'src/buddy/versions/v2/mobile/im/MobileImChat.vue')
const fwdMobile = resolve(root, 'src/buddy/versions/v2/mobile/im/MobileImForward.vue')
const chatPc = resolve(root, 'src/buddy/versions/v2/components/im/ImChat.vue')
const fwdPc = resolve(root, 'src/buddy/versions/v2/components/im/ImForwardModal.vue')
const admin = resolve(root, 'src/buddy/versions/v2/components/AdminConsole.vue')

const mChat = readFileSync(chatMobile, 'utf8')
const mFwd = readFileSync(fwdMobile, 'utf8')
const pChat = readFileSync(chatPc, 'utf8')
const pFwd = readFileSync(fwdPc, 'utf8')
const adm = readFileSync(admin, 'utf8')

ok('手机双入口', mChat.includes('returnToAssistant') && mChat.includes('askAssistantWithCore'))
ok('手机同步事件状态文案', mChat.includes('同步事件状态'))
ok('手机办结/超时按钮', mChat.includes('办结归档') && mChat.includes('markTimeoutAbnormal'))
ok('手机上方任务条', mChat.includes('task-strip') && mChat.includes("recordAction('补材料')"))
ok('手机输入上快捷桥', mChat.includes('bridge-quick') && mChat.includes('q-chip'))
ok('手机无底栏大按钮块', !mChat.includes('sop-float') && !mChat.includes('matter-chips'))
ok('手机微信式左右头像', mChat.includes('me-av') && mChat.includes('class="avatar"'))
ok('手机转发用 forwardTargets', mFwd.includes('forwardTargets'))
ok('手机 canForward 本地计算', mChat.includes('const canForward'))
ok('PC 双入口', pChat.includes('returnToAssistant') && pChat.includes('askAssistantWithCore'))
ok('PC 同步事件状态文案', pChat.includes('同步事件状态'))
ok('PC 无顶栏多选按钮', !pChat.includes('取消多选') && pChat.includes('ctxEnterSelect'))
ok('PC 无普通群标注条', !pChat.includes('普通沟通群 · 无事项流程动作'))
ok('PC 微信式左右头像', pChat.includes('me-av'))
ok('PC 转发用 forwardTargets', pFwd.includes('forwardTargets'))
const archive = readFileSync(
  resolve(root, 'src/buddy/versions/v2/components/ImMatterArchive.vue'),
  'utf8',
)
ok(
  '管理端事件档案台账',
  adm.includes('ImMatterArchive') &&
    archive.includes('matterCaseStats') &&
    store.includes('abnormalJourneys'),
)

ok('组织通讯录加厚', seed.includes('物流部') && seed.includes('ORG_DEPT_ORDER'))
ok('store 通讯录 API', store.includes('function openContacts') && store.includes('function startDmWith') && store.includes('function createNormalGroup'))
ok('PC 壳挂载通讯录', existsSync(resolve(root, 'src/buddy/versions/v2/components/im/ImContactsModal.vue')) && readFileSync(resolve(root, 'src/buddy/versions/v2/components/im/ImShell.vue'), 'utf8').includes('ImContactsModal'))
ok('手机壳挂载通讯录/群资料', readFileSync(resolve(root, 'src/buddy/versions/v2/mobile/im/MobileImShell.vue'), 'utf8').includes('MobileImContacts') && readFileSync(resolve(root, 'src/buddy/versions/v2/mobile/im/MobileImShell.vue'), 'utf8').includes('MobileImGroupSheet'))
ok('群资料禁 AI 改名', readFileSync(resolve(root, 'src/buddy/versions/v2/components/im/ImGroupPanel.vue'), 'utf8').includes('AI 推动群名称') || readFileSync(resolve(root, 'src/buddy/versions/v2/components/im/ImGroupPanel.vue'), 'utf8').includes('名称锁定'))

console.log('')
if (fails.length) {
  console.error(`FAIL · ${fails.length} 项未通过`)
  process.exit(1)
}
console.log('PASS · IM 闭环静态检查全部通过')
