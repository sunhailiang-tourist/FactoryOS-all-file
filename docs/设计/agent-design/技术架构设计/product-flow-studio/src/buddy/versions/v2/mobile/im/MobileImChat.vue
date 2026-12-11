<script setup lang="ts">
/**
 * 手机 · IM 会话详情 — 1:1 微信交互：长按/右键菜单 · 多选底栏 · 制造业动作条
 * 桌面演示：右键等同微信长按 → 复制/转发/多选；转发走「发送给」sheet
 * 无右上角「多选」入口；对话详情页由 MobileShell 隐藏一级底栏
 */
import { computed, nextTick, onUnmounted, ref, watch } from 'vue'
import { imStore as im } from '../../mock/im'
import { useImLive } from '../../mock/im/use-im-live'
import { v2Store as s } from '../../mock/store'
import type { ImMessage } from '../../mock/im/types'
import WorkRecordAttachList from '../../components/WorkRecordAttachList.vue'
import PlusIconGrid from '../../components/PlusIconGrid.vue'
import type { PlusGridItem } from '../../components/PlusIconGrid.vue'
import VoiceCallOverlay from '../../components/im/VoiceCallOverlay.vue'
import ImAndonCard from '../../components/im/ImAndonCard.vue'
import ImAndonOfferCard from '../../components/im/ImAndonOfferCard.vue'
import ImMatterTimeline from '../../components/im/ImMatterTimeline.vue'
import ImMsgReadReceipt from '../../components/im/ImMsgReadReceipt.vue'

const listEl = ref<HTMLElement | null>(null)
const chatRoot = ref<HTMLElement | null>(null)
const voiceMode = ref(false)
const { liveMessages } = useImLive()
const imUiRev = im.imUiRev
let pressTimer: number | null = null
let pressMoved = false

const menuMsg = computed(() => {
  const id = im.ctxMenu.value?.msgId
  if (!id) return null
  return im.activeConv.value?.messages.find((m) => m.id === id) ?? null
})

const hasDraft = computed(() => !!im.imDraft.value.trim())
const unreadBadge = computed(() => {
  const n = im.unreadTotal.value
  if (!n) return ''
  return n > 99 ? '99+' : String(n)
})

watch(
  () => liveMessages.value.length,
  async () => {
    await nextTick()
    await nextTick()
    if (listEl.value) listEl.value.scrollTop = listEl.value.scrollHeight
  },
)

watch(
  () => im.activeConvId.value,
  () => {
    voiceMode.value = false
  },
)

watch(
  () => [im.focusImMsgId.value, im.focusImNonce.value] as const,
  async ([id]) => {
    if (!id) return
    await nextTick()
    const el = listEl.value?.querySelector(`[data-mid="${id}"]`) as HTMLElement | null
    el?.scrollIntoView({ block: 'center', behavior: 'smooth' })
  },
)

onUnmounted(() => {
  if (pressTimer != null) window.clearTimeout(pressTimer)
})

function who(fromId: string) {
  return im.displayName(im.activeConv.value, fromId)
}

function isMe(m: ImMessage) {
  return m.fromId === im.meId.value
}

function showName(m: ImMessage) {
  return !isMe(m) && m.kind !== 'system' && m.kind !== 'ai_open'
}

function onSend() {
  if (!hasDraft.value) return
  im.sendText()
  im.closeAttachPanel()
}

function toggleVoiceMode() {
  voiceMode.value = !voiceMode.value
  im.closeAttachPanel()
}

function clearPress() {
  if (pressTimer != null) {
    window.clearTimeout(pressTimer)
    pressTimer = null
  }
}

function openMenuAt(m: ImMessage, clientX: number, clientY: number) {
  if (m.kind === 'system') return
  const root = chatRoot.value?.getBoundingClientRect()
  const x = root ? Math.min(Math.max(12, clientX - root.left - 70), root.width - 220) : 24
  const y = root ? Math.min(Math.max(56, clientY - root.top - 90), root.height - 160) : 120
  im.openCtxMenu(m.id, x, y)
}

function startPress(m: ImMessage, x: number, y: number) {
  if (im.selectMode.value) return
  pressMoved = false
  clearPress()
  pressTimer = window.setTimeout(() => {
    openMenuAt(m, x, y)
    pressTimer = null
  }, 450)
}

function onTouchStart(e: TouchEvent, m: ImMessage) {
  const t = e.touches[0]
  if (!t) return
  startPress(m, t.clientX, t.clientY)
}

function onTouchMove() {
  pressMoved = true
  clearPress()
}

function onTouchEnd() {
  clearPress()
}

function onMouseDown(e: MouseEvent, m: ImMessage) {
  if (e.button !== 0) return
  startPress(m, e.clientX, e.clientY)
}

function onMouseUp() {
  clearPress()
}

/** 桌面演示手机框：右键 = 微信长按，弹出同一菜单并走转发流程 */
function onContextMenu(e: MouseEvent, m: ImMessage) {
  e.preventDefault()
  e.stopPropagation()
  clearPress()
  if (im.selectMode.value) {
    im.toggleSelect(m.id)
    return
  }
  openMenuAt(m, e.clientX, e.clientY)
}

function onBubbleClick(m: ImMessage) {
  if (pressMoved) return
  if (im.selectMode.value) im.toggleSelect(m.id)
}

function back() {
  im.closeAttachPanel()
  im.exitSelectMode()
  im.closeCtx()
  im.backToList()
}

function favoriteStub() {
  im.closeCtx()
  im.showToast('已收藏（演示）')
}

function remindStub() {
  im.closeCtx()
  im.showToast('已设置提醒（演示）')
}

const canForward = computed(() => im.selectedMsgIds.value.length > 0)

const hasAssistantBind = computed(() => im.isAiPush(im.activeConv.value))
const lifecycleLabel = computed(() => im.progressTag(im.activeConv.value!) || '')
const andonUnclaimed = computed(() => {
  const a = im.findAndon(im.activeConv.value)
  return !!a && !a.ownerId
})

const plusItems = computed<PlusGridItem[]>(() => {
  const items: PlusGridItem[] = [
    { id: 'cam', label: '拍照', ico: 'cam', onClick: () => im.pickAttachCamera() },
    { id: 'album', label: '相册', ico: 'album', onClick: () => im.pickAttachAlbum() },
    { id: 'file', label: '文件', ico: 'file', onClick: () => im.pickAttachFile() },
  ]
  if (im.canStartVoiceCall.value) {
    items.push({
      id: 'call',
      label: '语音通话',
      ico: 'call',
      onClick: () => im.startVoiceCall(),
    })
  }
  if (s.canSeeObserve.value) {
    items.push({
      id: 'records',
      label: '工作记录',
      ico: 'record',
      onClick: () => im.openWorkRecordAttach(),
    })
  }
  return items
})

function onForwardSelected() {
  if (!canForward.value) {
    im.showToast('请先选择要转发的消息')
    return
  }
  im.forwardSelected()
}
</script>

<template>
  <div ref="chatRoot" class="wx-chat" :data-im-rev="imUiRev" @click="im.closeCtx()">
    <!-- 普通导航 / 多选导航 -->
    <header v-if="!im.selectMode.value" class="nav">
      <button type="button" class="back" @click="back">
        ‹
        <i v-if="unreadBadge" class="badge">{{ unreadBadge }}</i>
      </button>
      <div class="titles">
        <strong>
          {{ im.activeConv.value?.title
          }}<template v-if="im.activeConv.value?.kind === 'group'"
            >({{ im.activeConv.value.memberIds.length }})</template
          >
        </strong>
        <small v-if="im.activeConv.value?.matterTitle">{{
          im.activeConv.value.matterTitle
        }}</small>
        <small v-if="hasAssistantBind" class="life">{{ lifecycleLabel }}</small>
      </div>
      <button
        type="button"
        class="more"
        aria-label="更多"
        @click.stop="
          im.activeConv.value?.kind === 'group'
            ? (im.groupPanelOpen.value = true)
            : im.showToast('单聊资料（演示）')
        "
      >···</button>
    </header>
    <header v-else class="nav select-nav">
      <button type="button" class="cancel" @click="im.exitSelectMode()">取消</button>
      <strong class="sel-title">已选择 {{ im.selectedCount.value }} 条消息</strong>
      <span class="pad" />
    </header>

    <!-- AI 推动 · 上方任务条（补材料 / 催办等） -->
    <!-- AI 推动 · 办结/异常在顶；催办/补材料/回写在任务卡 -->
    <div
      v-if="!im.selectMode.value && hasAssistantBind"
      class="task-strip"
    >
      <button
        type="button"
        :disabled="im.activeConv.value?.lifecycle === 'closed'"
        @click="im.recordAction('归档')"
      >
        {{
          im.activeConv.value?.lifecycle === 'settling' || im.activeConv.value?.dissolvePending
            ? '立即解散'
            : '办结归档'
        }}
      </button>
      <button
        v-if="
          im.activeConv.value?.lifecycle === 'open' ||
          im.activeConv.value?.lifecycle === 'timeout_abnormal'
        "
        type="button"
        class="warn"
        :disabled="im.activeConv.value?.lifecycle === 'timeout_abnormal'"
        @click="im.markTimeoutAbnormal()"
      >
        {{ im.activeConv.value?.lifecycle === 'timeout_abnormal' ? '警告中' : '超时异常' }}
      </button>
    </div>

    <div
      v-if="
        !im.selectMode.value &&
        (im.activeConv.value?.lifecycle === 'timeout_abnormal' || andonUnclaimed)
      "
      class="hang-banner"
      role="status"
    >
      <strong>{{ andonUnclaimed && im.activeConv.value?.lifecycle !== 'timeout_abnormal' ? '待认领' : '超时异常' }}</strong>
      <span v-if="andonUnclaimed && im.activeConv.value?.lifecycle !== 'timeout_abnormal'">
        异常卡未认领 · 请先认领
      </span>
      <span v-else>卡点未消 · 全员可见 · 步骤可续 · 已记行政存档</span>
    </div>

    <div
      v-if="!im.selectMode.value && im.awaitingRewrite(im.activeConv.value)"
      class="rewrite-banner"
      role="status"
    >
      <strong>待回写结案</strong>
      <span>现场核实不是办结。请点任务卡「回写」后才会解散。</span>
    </div>

    <ImMatterTimeline v-if="!im.selectMode.value" />

    <div ref="listEl" class="msgs">
      <div
        v-for="m in liveMessages"
        :key="m.id"
        class="row"
        :data-mid="m.id"
        :class="{
          me: isMe(m) && m.kind !== 'system',
          sys: m.kind === 'system',
          selecting: im.selectMode.value && m.kind !== 'system',
          pick: im.selectMode.value && im.selectedMsgIds.value.includes(m.id),
          focus: menuMsg?.id === m.id,
          'im-flash': m.id === im.focusImMsgId.value,
        }"
        @click="onBubbleClick(m)"
        @touchstart.passive="onTouchStart($event, m)"
        @touchmove.passive="onTouchMove"
        @touchend="onTouchEnd"
        @touchcancel="onTouchEnd"
        @mousedown="onMouseDown($event, m)"
        @mouseup="onMouseUp"
        @mouseleave="onMouseUp"
        @contextmenu.prevent="onContextMenu($event, m)"
      >
        <button
          v-if="im.selectMode.value && m.kind !== 'system'"
          type="button"
          class="radio"
          :class="{ on: im.selectedMsgIds.value.includes(m.id) }"
          @click.stop="im.toggleSelect(m.id)"
        >
          <span v-if="im.selectedMsgIds.value.includes(m.id)">✓</span>
        </button>

        <div
          v-if="m.kind !== 'system' && !isMe(m)"
          class="avatar"
        >
          {{ who(m.fromId).slice(0, 1) }}
        </div>

        <div class="col" :class="{ end: isMe(m) && m.kind !== 'system' }">
            <span v-if="showName(m)" class="from">{{ who(m.fromId) }}</span>

            <div v-if="m.kind === 'system'" class="system">{{ m.text }}</div>

            <div v-else-if="m.kind === 'ai_open'" class="bubble ai">
              <div class="ai-tag">Buddy AI · 诊断开场</div>
              <p class="body">{{ m.text }}</p>
            </div>

            <div v-else-if="m.kind === 'image'" class="bubble media" :class="{ me: isMe(m) }">
              <img :src="m.imageUrl" :alt="m.text" draggable="false" />
              <p class="cap">{{ m.text }}</p>
              <i v-if="m.forwarded" class="fwd-tag">转发</i>
            </div>

            <div v-else-if="m.kind === 'file'" class="bubble file" :class="{ me: isMe(m) }">
              <div class="file-ico">{{ m.fileExt || 'FILE' }}</div>
              <div class="file-meta">
                <strong>{{ m.fileName }}</strong>
                <small>{{ m.fileSize }}</small>
              </div>
              <i v-if="m.forwarded" class="fwd-tag">转发</i>
            </div>

            <div
              v-else-if="m.kind === 'task_card'"
              class="bubble card"
              :class="{ me: isMe(m) }"
            >
              <div
                class="card-body"
                role="button"
                tabindex="0"
                @click.stop="m.matterId && s.canSeeObserve.value && s.openTask(m.matterId)"
              >
                <div class="card-h">工作记录</div>
                <strong>{{ m.matterTitle }}</strong>
                <em v-if="m.matterStatus">{{ m.matterStatus }}</em>
                <p>{{ m.text }}</p>
                <span v-if="m.matterId && s.canSeeObserve.value" class="card-go">查看工作记录 ›</span>
                <i v-if="m.forwarded" class="fwd-tag">转发</i>
              </div>
              <div
                v-if="im.canMatterCardActions(im.activeConv.value, m)"
                class="card-acts"
                @click.stop
              >
                <button type="button" @click="im.recordAction('催办')">{{
                  im.activeConv.value?.flowScene === 'challenge' ||
                  im.activeConv.value?.flowScene === 'trace'
                    ? '再催一次'
                    : '催办'
                }}</button>
                <button type="button" @click="im.recordAction('补材料')">补材料</button>
                <button
                  type="button"
                  class="primary"
                  :class="{ need: im.awaitingRewrite(im.activeConv.value) }"
                  @click="im.openRewritePreview()"
                >
                  回写
                </button>
              </div>
            </div>

            <div v-else-if="m.kind === 'andon_card' && m.andon" class="bubble ticket">
              <ImAndonCard :msg="m" compact />
            </div>

            <div v-else-if="m.kind === 'andon_offer' && m.reassignOffer" class="bubble ticket">
              <ImAndonOfferCard :msg="m" compact />
            </div>

            <div
              v-else-if="m.kind === 'dissolve_notice' || m.kind === 'close_suggest'"
              class="bubble close-sug"
            >
              <div class="ai-tag">Buddy AI · 解散预告</div>
              <strong class="cs-title">{{ m.matterTitle || '事项' }}</strong>
              <p class="cs-status">
                {{
                  im.activeConv.value?.dissolved || im.activeConv.value?.lifecycle === 'closed'
                    ? '场景群已解散'
                    : im.activeConv.value?.dissolvePending
                      ? im.dissolveRemainLabel(im.activeConv.value)
                      : m.matterStatus || '冷静期中'
                }}
              </p>
              <div class="cs-block">
                <span class="cs-k">办结结论</span>
                <p class="cs-v">{{ m.text }}</p>
              </div>
              <p class="cs-hint">
                默认冷静期 {{ im.dissolvePolicy.value.coolDownHours }} 小时 · 期间有交流将重计 ·
                到期自动解散
              </p>
              <div
                v-if="
                  !im.activeConv.value?.dissolved && im.activeConv.value?.lifecycle !== 'closed'
                "
                class="close-acts"
                @click.stop
              >
                <button type="button" class="primary" @click="im.openCloseConfirm('suggest')">
                  立即解散
                </button>
                <button type="button" class="ghost" @click="im.deferCloseSuggest()">知道了</button>
              </div>
            </div>

            <div
              v-else-if="m.kind === 'voice_call_summary' && m.callSummary"
              class="bubble call-sum"
              :class="{ pending: m.callSummary.pendingKeep }"
            >
              <div class="card-h">语音通话摘要</div>
              <strong>与 {{ m.callSummary.peerName }} · {{ m.callSummary.durationSec }}″</strong>
              <p class="sum-label">关键点</p>
              <ul>
                <li v-for="(p, i) in m.callSummary.points" :key="'p' + i">{{ p }}</li>
              </ul>
              <p class="sum-label">待办</p>
              <ul>
                <li v-for="(t, i) in m.callSummary.todos" :key="'t' + i">{{ t }}</li>
              </ul>
              <details v-if="m.callSummary.transcript?.length" class="tx">
                <summary>查看转写（{{ m.callSummary.transcript.length }} 句）</summary>
                <p v-for="line in m.callSummary.transcript" :key="line.id">
                  <b>{{ line.fromName }}：</b>{{ line.text }}
                </p>
              </details>
              <div v-if="m.callSummary.pendingKeep" class="sum-acts">
                <button type="button" class="keep" @click.stop="im.keepCallSummary(m.id)">
                  保留摘要
                </button>
                <button type="button" class="drop" @click.stop="im.discardCallSummary(m.id)">
                  不保留
                </button>
              </div>
              <p v-else class="kept">已保留在本会话</p>
            </div>

            <div
              v-else-if="m.kind === 'chat_record'"
              class="bubble record"
              :class="{ me: isMe(m) }"
              @click.stop="im.openRecordDetail(m)"
            >
              <div class="card-h">聊天记录</div>
              <strong>{{ m.recordFrom || '会话' }}的聊天记录</strong>
              <ul v-if="m.recordItems?.length" class="rec-lines">
                <li v-for="(line, i) in m.recordItems.slice(0, 4)" :key="i">
                  <b>{{ line.fromName }}：</b>{{ line.text }}
                </li>
              </ul>
              <p v-else class="rec-fallback">{{ m.text }}</p>
              <span class="rec-more"
                >共 {{ m.recordCount || m.recordItems?.length || 0 }} 条 · 点击查看</span
              >
            </div>

            <div v-else class="bubble text" :class="{ me: isMe(m) }">
              <p class="body">{{ m.text }}</p>
              <i v-if="m.forwarded" class="fwd-tag">转发</i>
            </div>

            <ImMsgReadReceipt
              v-if="
                im.activeConv.value &&
                im.shouldShowReadReceipt(im.activeConv.value, m)
              "
              :conv="im.activeConv.value"
              :msg="m"
            />
          </div>

        <div v-if="m.kind !== 'system' && isMe(m)" class="avatar me-av">
          {{ who(m.fromId).slice(0, 1) }}
        </div>
      </div>
    </div>

    <!-- 长按浮层（微信式深色图标菜单） -->
    <div
      v-if="im.ctxMenu.value && !im.selectMode.value"
      class="wx-menu"
      :style="{ left: im.ctxMenu.value.x + 'px', top: im.ctxMenu.value.y + 'px' }"
      @click.stop
    >
      <button type="button" @click="im.ctxCopy()">
        <i>⧉</i><span>复制</span>
      </button>
      <button type="button" @click="im.ctxForward()">
        <i>↗</i><span>转发</span>
      </button>
      <button type="button" @click="favoriteStub">
        <i>□</i><span>收藏</span>
      </button>
      <button type="button" @click="im.ctxEnterSelect()">
        <i>☰</i><span>多选</span>
      </button>
      <button type="button" @click="remindStub">
        <i>🔔</i><span>提醒</span>
      </button>
    </div>

    <div
      v-if="im.attachPanelOpen.value && !im.selectMode.value"
      class="attach-backdrop"
      aria-hidden="true"
      @click="im.closeAttachPanel()"
    />

    <!-- AI 推动 · 输入框上方快捷 -->
    <div
      v-if="!im.selectMode.value && hasAssistantBind"
      class="bridge-quick"
      @click.stop
    >
      <button type="button" class="q-chip" @click="im.returnToAssistant()">
        回到助理
      </button>
      <button type="button" class="q-chip accent" @click="im.askAssistantWithCore()">
        同步事件状态
      </button>
    </div>

    <!-- 微信底栏：语音 | 输入 | 表情 | +/发送 · 加号面板在输入栏下方 -->
    <div v-if="!im.selectMode.value" class="dock" @click.stop>
      <form class="composer" @submit.prevent="onSend">
        <!-- 微信：音波 ↔ 键盘；点音波 → 中间变「按住 说话」 -->
        <button
          type="button"
          class="tool voice"
          :aria-label="voiceMode ? '切换键盘' : '切换语音'"
          @click="toggleVoiceMode"
        >
          <span class="ico-voice" :class="{ kb: voiceMode }" aria-hidden="true" />
        </button>

        <button
          v-if="voiceMode"
          type="button"
          class="hold"
          @pointerdown.prevent="im.showToast('按住说话（演示）')"
        >
          按住 说话
        </button>
        <input
          v-else
          v-model="im.imDraft.value"
          class="field"
          placeholder="发消息…"
          maxlength="500"
          @focus="im.closeAttachPanel()"
        />

        <button
          type="button"
          class="tool emoji"
          aria-label="表情"
          @click="im.showToast('表情（演示）')"
        >
          <span class="ico-emoji" aria-hidden="true" />
        </button>

        <button
          v-if="hasDraft && !voiceMode"
          type="submit"
          class="send"
        >
          发送
        </button>
        <button
          v-else
          type="button"
          class="tool plus"
          :class="{ on: im.attachPanelOpen.value }"
          aria-label="更多"
          @click="im.toggleAttachPanel()"
        >
          <span class="ico-plus" aria-hidden="true" />
        </button>
      </form>

      <div v-if="im.attachPanelOpen.value" class="attach" @click.stop>
        <template v-if="im.attachSheetView.value === 'root'">
          <PlusIconGrid :items="plusItems" adaptive-rows :cols="4" />
        </template>
        <WorkRecordAttachList
          v-else-if="im.attachSheetView.value === 'records'"
          mode="im"
          @back="im.attachSheetView.value = 'root'"
          @pick="s.sendWorkRecordFromAttach"
        />
        <template v-else>
          <button type="button" class="att-back" @click="im.attachSheetView.value = 'root'">
            ‹ 返回
          </button>
          <div class="attach-files">
            <button
              v-for="f in im.MOCK_UPLOAD_FILES"
              :key="f.id"
              type="button"
              class="file-tile"
              @click="im.sendMockFile(f.id)"
            >
              <span class="ps-ico file" aria-hidden="true" />
              <div>
                <strong>{{ f.fileName }}</strong>
                <em>{{ f.fileSize }}</em>
              </div>
            </button>
          </div>
        </template>
      </div>
    </div>

    <nav v-else class="multi-bar" @click.stop>
      <button type="button" :disabled="!canForward" @click="onForwardSelected">
        <i>↗</i><span>转发</span>
      </button>
      <button type="button" :disabled="!canForward" @click="im.copySelected()">
        <i>⧉</i><span>复制</span>
      </button>
      <button
        type="button"
        :disabled="!canForward"
        @click="im.showToast('已收藏（演示）')"
      >
        <i>□</i><span>收藏</span>
      </button>
      <button type="button" :disabled="!canForward" @click="im.deleteSelected()">
        <i>⌫</i><span>删除</span>
      </button>
      <button type="button" @click="im.showToast('更多（演示）')">
        <i>···</i><span>更多</span>
      </button>
    </nav>

    <p v-if="im.toast.value" class="toast">{{ im.toast.value }}</p>

    <!-- 合并转发包详情（微信式点开） -->
    <div
      v-if="im.recordDetail.value"
      class="rec-mask"
      @click.self="im.closeRecordDetail()"
    >
      <div class="rec-sheet">
        <header>
          <strong>{{ im.recordDetail.value.recordFrom || '会话' }}的聊天记录</strong>
          <button type="button" @click="im.closeRecordDetail()">关闭</button>
        </header>
        <ul>
          <li
            v-for="(line, i) in im.recordDetail.value.recordItems || []"
            :key="i"
          >
            <b>{{ line.fromName }}</b>
            <span v-if="line.kind === 'image'">[图片] {{ line.text }}</span>
            <span v-else-if="line.kind === 'file'">[文件] {{ line.fileName || line.text }}</span>
            <span v-else-if="line.kind === 'task_card'"
              >[任务卡] {{ line.matterTitle || line.text }}</span
            >
            <span v-else-if="line.kind === 'andon_card'">[异常卡] {{ line.text }}</span>
            <span v-else>{{ line.text }}</span>
          </li>
        </ul>
      </div>
    </div>

    <div v-if="im.andonReassignOpen.value" class="andon-pick" @click.self="im.closeAndonReassign()">
      <div class="andon-pick-card">
        <strong>指定接应人</strong>
        <p class="pick-lead">不在本群的人会由 Buddy AI 拉入并 @ 接应。短信/外呼只在临近或超时才发。</p>
        <button
          v-for="p in im.andonReassignTargets(im.activeConv.value)"
          :key="p.id"
          type="button"
          @click="im.reassignAndon(p.id)"
        >
          {{ p.name
          }}{{
            im.activeConv.value && !im.isInAndonGroup(im.activeConv.value, p.id) ? ' · 将拉入' : ''
          }}
        </button>
        <button type="button" class="ghost" @click="im.closeAndonReassign()">取消</button>
      </div>
    </div>

    <div v-if="im.andonRejectOpen.value" class="andon-pick" @click.self="im.closeAndonReject()">
      <div class="andon-pick-card">
        <strong>拒绝接应</strong>
        <p class="pick-lead">原因会回传给发起人，并写入档案。</p>
        <textarea
          v-model="im.andonRejectReason.value"
          rows="3"
          placeholder="填写拒绝原因"
        />
        <button type="button" class="primary" @click="im.rejectAndonOffer()">提交拒绝</button>
        <button type="button" class="ghost" @click="im.closeAndonReject()">取消</button>
      </div>
    </div>

    <div v-if="im.andonTimeoutNoteOpen.value" class="andon-pick" @click.self="im.closeAndonTimeoutNote()">
      <div class="andon-pick-card">
        <strong>补充超时未接理由</strong>
        <p class="pick-lead">本轮已作废。理由只进行政档案，不恢复接应。</p>
        <textarea
          v-model="im.andonTimeoutNote.value"
          rows="3"
          placeholder="填写超时未接理由"
        />
        <button type="button" class="primary" @click="im.submitAndonTimeoutNote()">提交理由</button>
        <button type="button" class="ghost" @click="im.closeAndonTimeoutNote()">取消</button>
      </div>
    </div>

    <VoiceCallOverlay />
  </div>
</template>

<style scoped>
.wx-chat {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #ededed;
  position: relative;
  color: #111;
  user-select: none;
  -webkit-user-select: none;
}

.nav {
  position: relative;
  z-index: 25;
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 6px 8px;
  background: #ededed;
  border-bottom: 0.5px solid rgba(0, 0, 0, 0.06);
  min-height: 44px;
}

.select-nav {
  justify-content: space-between;
}

.back,
.more,
.cancel {
  border: none;
  background: transparent;
  color: #576b95;
  cursor: pointer;
}

.back {
  position: relative;
  width: 44px;
  height: 36px;
  font-size: 28px;
  line-height: 1;
  display: inline-flex;
  align-items: center;
  justify-content: flex-start;
}

.back .badge {
  position: absolute;
  left: 18px;
  top: 4px;
  min-width: 16px;
  height: 16px;
  padding: 0 4px;
  border-radius: 999px;
  background: #fa5151;
  color: #fff;
  font-size: 10px;
  font-style: normal;
  font-weight: 700;
  line-height: 16px;
  text-align: center;
}

.more {
  width: 36px;
  font-size: 18px;
  letter-spacing: 1px;
}

.cancel {
  font-size: 16px;
  padding: 8px 10px;
  min-width: 56px;
  text-align: left;
}

.titles {
  flex: 1;
  min-width: 0;
  text-align: center;
}

.titles strong,
.sel-title {
  display: block;
  font-size: 16px;
  font-weight: 600;
  color: #000;
}

.titles small {
  display: block;
  font-size: 11px;
  color: #888;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.titles small.life {
  color: #c45c26;
}

.sel-title {
  flex: 1;
  text-align: center;
  font-size: 16px;
}

.pad {
  width: 56px;
}

.task-strip {
  display: flex;
  gap: 6px;
  padding: 6px 10px;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  background: #f7f7f7;
  border-bottom: 0.5px solid rgba(0, 0, 0, 0.04);
  scrollbar-width: none;
}

.task-strip::-webkit-scrollbar {
  display: none;
}

.task-strip button {
  flex: none;
  padding: 5px 10px;
  border-radius: 4px;
  border: none;
  background: #fff;
  font-size: 12px;
  line-height: 1.2;
  color: #1a5c4c;
  box-shadow: 0 0 0 0.5px rgba(45, 154, 127, 0.35);
  cursor: pointer;
  white-space: nowrap;
}

.task-strip button.warn {
  color: #a03a1a;
  box-shadow: 0 0 0 0.5px rgba(196, 92, 38, 0.45);
}

.task-strip button:disabled {
  opacity: 0.4;
}

.hang-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 6px 10px;
  padding: 8px 12px;
  background: linear-gradient(90deg, #fff6ef, #fffaf6);
  border-bottom: 0.5px solid rgba(196, 92, 38, 0.25);
  color: #6b3a22;
  font-size: 12px;
  line-height: 1.4;
}

.hang-banner strong {
  flex-shrink: 0;
  padding: 2px 8px;
  border-radius: 999px;
  background: #c45c26;
  color: #fff;
  font-size: 11px;
}

.rewrite-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 6px 10px;
  padding: 8px 12px;
  background: #eef7f4;
  border-bottom: 0.5px solid rgba(45, 154, 127, 0.2);
  color: #1a5c4c;
  font-size: 12px;
  line-height: 1.4;
}

.rewrite-banner strong {
  flex-shrink: 0;
  padding: 2px 8px;
  border-radius: 999px;
  background: #2d9a7f;
  color: #fff;
  font-size: 11px;
}

.card-acts .primary.need {
  box-shadow: 0 0 0 3px rgba(45, 154, 127, 0.28);
}

@keyframes im-msg-flash {
  0%,
  100% {
    background-color: transparent;
  }
  18%,
  52% {
    background-color: rgba(45, 154, 127, 0.16);
  }
  35%,
  70% {
    background-color: rgba(45, 154, 127, 0.06);
  }
}

.row.im-flash {
  border-radius: 12px;
  animation: im-msg-flash 0.55s ease 3;
}

.bridge-quick {
  position: relative;
  z-index: 21;
  display: flex;
  gap: 6px;
  padding: 8px 12px 0;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  background: #f7f7f7;
  border-top: 0.5px solid rgba(0, 0, 0, 0.04);
  scrollbar-width: none;
}

.bridge-quick::-webkit-scrollbar {
  display: none;
}

.q-chip {
  flex: 0 0 auto;
  padding: 5px 11px;
  border-radius: 999px;
  border: 0.5px solid rgba(0, 0, 0, 0.08);
  background: rgba(0, 0, 0, 0.03);
  color: #444;
  font-size: 12px;
  line-height: 1.25;
  font-weight: 500;
  letter-spacing: 0.01em;
  white-space: nowrap;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.q-chip.accent {
  border-color: rgba(42, 111, 160, 0.22);
  background: rgba(42, 111, 160, 0.08);
  color: #2a6fa0;
  font-weight: 600;
}

.q-chip:active {
  transform: scale(0.97);
  opacity: 0.88;
}

.msgs {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 10px 10px 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}

.row.sys {
  justify-content: center;
}

.row.selecting {
  gap: 6px;
}

.row.focus .bubble.text.me,
.row.focus .bubble.media.me,
.row.focus .bubble.file.me,
.row.focus .bubble.card.me {
  background: #95ec69;
}

.radio {
  width: 16px;
  height: 16px;
  margin-top: 12px;
  border-radius: 50%;
  border: 1.2px solid #c6c6c6;
  background: transparent;
  flex: none;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 9px;
  line-height: 1;
  padding: 0;
  cursor: pointer;
  box-sizing: border-box;
}

.radio.on {
  background: #07c160;
  border-color: #07c160;
}

.avatar {
  width: 40px;
  height: 40px;
  border-radius: 4px;
  background: #2d9a7f;
  color: #fff;
  font-size: 14px;
  font-weight: 700;
  display: grid;
  place-items: center;
  flex: none;
}

.avatar.me-av {
  background: #576b95;
}

.col {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  max-width: min(240px, calc(100% - 48px));
  min-width: 0;
}

.col.end {
  align-items: flex-end;
  margin-left: auto;
}

.from {
  font-size: 12px;
  color: #888;
  margin: 0 0 3px 2px;
}

.system {
  font-size: 12px;
  color: #b2b2b2;
  text-align: center;
  padding: 4px 10px;
  max-width: 90%;
}

.bubble {
  padding: 10px 12px;
  border-radius: 4px;
  background: #fff;
  color: #111;
  position: relative;
}

.bubble.me {
  background: #95ec69;
}

.bubble.ai {
  background: #e8f3ff;
  border-radius: 4px;
}

.ai-tag {
  font-size: 11px;
  font-weight: 700;
  color: #2a6fa0;
  margin-bottom: 4px;
}

.body {
  margin: 0;
  font-size: 16px;
  line-height: 22px;
  color: #111;
  white-space: pre-wrap;
  word-break: break-word;
}

.bubble.media {
  padding: 3px;
  max-width: 200px;
}

.bubble.media img {
  display: block;
  width: 100%;
  border-radius: 2px;
}

.cap {
  margin: 4px 4px 2px;
  font-size: 12px;
  color: #333;
}

.bubble.file {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 180px;
  max-width: 240px;
}

.file-ico {
  width: 40px;
  height: 40px;
  border-radius: 4px;
  background: #fa9d3b;
  color: #fff;
  font-size: 10px;
  font-weight: 700;
  display: grid;
  place-items: center;
}

.file-meta strong {
  display: block;
  font-size: 15px;
  color: #111;
  font-weight: 500;
}

.file-meta small {
  font-size: 12px;
  color: #888;
}

.bubble.card {
  background: #fff8e8;
  min-width: 200px;
  max-width: 260px;
  padding: 0;
  overflow: hidden;
}

.bubble.card .card-body {
  padding: 10px 12px 8px;
  cursor: pointer;
}

.card-h {
  font-size: 11px;
  font-weight: 700;
  color: #a06a12;
}

.bubble.card strong {
  display: block;
  margin-top: 2px;
  font-size: 15px;
  color: #111;
}

.bubble.card em {
  display: block;
  font-style: normal;
  font-size: 12px;
  color: #c45c26;
}

.bubble.card p {
  margin: 4px 0 0;
  font-size: 12px;
  color: #666;
}

.card-acts {
  display: flex;
  gap: 6px;
  padding: 8px 10px 10px;
  border-top: 0.5px solid rgba(196, 140, 38, 0.2);
  background: rgba(255, 250, 240, 0.95);
}

.card-acts button {
  flex: 1;
  padding: 7px 0;
  border: none;
  border-radius: 6px;
  background: #fff;
  box-shadow: 0 0 0 0.5px rgba(0, 0, 0, 0.12);
  font-size: 13px;
  font-weight: 600;
  color: #111;
  cursor: pointer;
}

.card-acts button.primary {
  background: #07c160;
  box-shadow: none;
  color: #fff;
}

.bubble.ticket {
  padding: 0;
  background: transparent;
  max-width: none;
}

.andon-pick {
  position: absolute;
  inset: 0;
  z-index: 20;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: flex-end;
  justify-content: center;
}

.andon-pick-card {
  width: 100%;
  max-height: 72%;
  overflow: auto;
  padding: 12px 14px calc(20px + env(safe-area-inset-bottom, 0px));
  border-radius: 14px 14px 0 0;
  background: #fff;
  display: flex;
  flex-direction: column;
  gap: 8px;
  box-shadow: 0 -8px 24px rgba(0, 0, 0, 0.08);
}

.andon-pick-card::before {
  content: '';
  align-self: center;
  width: 36px;
  height: 4px;
  margin: 2px 0 6px;
  border-radius: 999px;
  background: #ddd;
}

.pick-lead {
  margin: 0;
  font-size: 12px;
  color: #888;
  line-height: 1.4;
}

.andon-pick-card textarea {
  width: 100%;
  box-sizing: border-box;
  padding: 10px 12px;
  min-height: 88px;
  border-radius: 10px;
  border: 0.5px solid #ddd;
  font: inherit;
  font-size: 16px;
  line-height: 1.45;
}

.andon-pick-card .primary {
  background: #07c160;
  color: #fff;
  text-align: center;
}

.andon-pick-card button {
  min-height: 44px;
  padding: 12px 14px;
  border: none;
  border-radius: 10px;
  background: #f7f7f7;
  text-align: left;
  font-size: 16px;
}

.andon-pick-card .ghost {
  text-align: center;
  color: #576b95;
  background: transparent;
}

.bubble.close-sug {
  max-width: 78%;
  background: linear-gradient(180deg, #eefaf3 0%, #fff 70%);
  border: 0.5px solid rgba(7, 193, 96, 0.35);
  border-radius: 8px;
  padding: 10px 12px 12px;
}

.bubble.close-sug .ai-tag {
  font-size: 12px;
  font-weight: 600;
  color: #07c160;
  margin-bottom: 6px;
}

.cs-title {
  display: block;
  font-size: 15px;
  font-weight: 650;
  color: #111;
  line-height: 1.35;
}

.cs-status {
  margin: 4px 0 0;
  font-size: 12px;
  color: #07c160;
}

.cs-block {
  margin-top: 8px;
  padding: 8px 10px;
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.03);
}

.cs-k {
  display: block;
  font-size: 11px;
  color: #888;
  margin-bottom: 2px;
}

.cs-v {
  margin: 0;
  font-size: 14px;
  line-height: 1.4;
  color: #222;
  word-break: break-word;
}

.cs-hint {
  margin: 8px 0 0;
  font-size: 11px;
  line-height: 1.4;
  color: #999;
}

.close-acts {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 12px;
}

.close-acts button {
  width: 100%;
  padding: 11px 12px;
  border: none;
  border-radius: 8px;
  font-size: 15px;
  font-weight: 600;
  line-height: 1.2;
  white-space: nowrap;
  cursor: pointer;
}

.close-acts button.primary {
  background: #07c160;
  color: #fff;
}

.close-acts button.ghost {
  background: #f5f5f5;
  color: #576b95;
}

.bubble.call-sum {
  background: linear-gradient(180deg, #f3faf7 0%, #fff 80%);
  border: 1px solid rgba(45, 154, 127, 0.25);
  min-width: 200px;
  max-width: 270px;
  padding: 12px;
  border-radius: 12px;
}

.bubble.call-sum.pending {
  box-shadow: 0 0 0 2px rgba(45, 154, 127, 0.12);
}

.bubble.call-sum .card-h {
  color: #1a6b56;
}

.bubble.call-sum strong {
  display: block;
  margin: 4px 0 8px;
  font-size: 15px;
  color: #111;
}

.sum-label {
  margin: 8px 0 4px;
  font-size: 11px;
  font-weight: 700;
  color: #5a6670;
}

.bubble.call-sum ul {
  margin: 0;
  padding-left: 1.1em;
  font-size: 13px;
  color: #2f3a44;
  line-height: 1.4;
}

.tx {
  margin-top: 8px;
  font-size: 12px;
  color: #5a6670;
}

.tx summary {
  cursor: pointer;
  color: #2a6fa0;
  font-weight: 650;
}

.tx p {
  margin: 6px 0 0;
  font-size: 12px;
  color: #3d4a54;
}

.sum-acts {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}

.sum-acts button {
  flex: 1;
  border: none;
  border-radius: 10px;
  padding: 10px 8px;
  font-size: 14px;
  font-weight: 650;
  cursor: pointer;
}

.sum-acts .keep {
  background: #2d9a7f;
  color: #fff;
}

.sum-acts .drop {
  background: rgba(0, 0, 0, 0.06);
  color: #5a6670;
}

.kept {
  margin: 10px 0 0;
  font-size: 12px;
  color: #1a6b56;
  font-weight: 650;
}

.bubble.card {
  cursor: default;
}

.card-go {
  display: inline-block;
  margin-top: 8px;
  font-size: 12px;
  font-weight: 650;
  color: #2a6fa0;
}

.bubble.record {
  background: #fff;
  min-width: 200px;
  max-width: 260px;
  cursor: pointer;
}

.rec-lines {
  list-style: none;
  margin: 6px 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.rec-lines li {
  font-size: 13px;
  line-height: 1.4;
  color: #333;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.rec-lines b {
  font-weight: 600;
  color: #576b95;
}

.rec-fallback {
  margin: 6px 0 0;
  font-size: 13px;
  color: #666;
  white-space: pre-wrap;
}

.rec-more {
  display: block;
  margin-top: 8px;
  padding-top: 6px;
  border-top: 0.5px solid rgba(0, 0, 0, 0.06);
  font-size: 12px;
  color: #888;
}

.rec-mask {
  position: absolute;
  inset: 0;
  z-index: 45;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: flex-end;
}

.rec-sheet {
  width: 100%;
  max-height: 72%;
  overflow: auto;
  background: #ededed;
  border-radius: 12px 12px 0 0;
}

.rec-sheet header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  background: #f7f7f7;
  position: sticky;
  top: 0;
}

.rec-sheet header strong {
  font-size: 16px;
  color: #111;
}

.rec-sheet header button {
  border: none;
  background: transparent;
  color: #576b95;
  font-size: 15px;
}

.rec-sheet ul {
  list-style: none;
  margin: 0;
  padding: 8px 0 20px;
  background: #fff;
}

.rec-sheet li {
  padding: 12px 16px;
  border-bottom: 0.5px solid rgba(0, 0, 0, 0.06);
  font-size: 15px;
  color: #111;
  line-height: 1.45;
}

.rec-sheet li b {
  display: block;
  font-size: 13px;
  color: #576b95;
  margin-bottom: 4px;
  font-weight: 600;
}

.fwd-tag {
  display: inline-block;
  margin-top: 6px;
  font-style: normal;
  font-size: 10px;
  color: #888;
  padding: 1px 5px;
  border-radius: 2px;
  background: rgba(0, 0, 0, 0.06);
}

.bubble.me .fwd-tag {
  background: rgba(0, 0, 0, 0.08);
}

/* 微信深色长按菜单 */
.wx-menu {
  position: absolute;
  z-index: 30;
  display: flex;
  gap: 2px;
  padding: 10px 8px 8px;
  border-radius: 8px;
  background: rgba(50, 50, 50, 0.96);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.28);
}

.wx-menu button {
  width: 52px;
  border: none;
  background: transparent;
  color: #fff;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 4px 0;
  cursor: pointer;
}

.wx-menu i {
  font-style: normal;
  font-size: 18px;
  line-height: 1;
  opacity: 0.95;
}

.wx-menu span {
  font-size: 11px;
  opacity: 0.92;
}

.attach-backdrop {
  position: absolute;
  inset: 0;
  z-index: 20;
  background: transparent;
}


.dock {
  position: relative;
  z-index: 21;
  background: #f7f7f7;
  border-top: 0.5px solid rgba(0, 0, 0, 0.12);
}

.composer {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 7px 8px 8px;
  background: #f7f7f7;
}

.tool {
  width: 36px;
  height: 36px;
  border: none;
  border-radius: 50%;
  background: transparent;
  padding: 0;
  flex: none;
  display: grid;
  place-items: center;
  cursor: pointer;
  position: relative;
}

.tool .ico-voice,
.tool .ico-emoji,
.tool .ico-plus {
  width: 30px;
  height: 30px;
  display: block;
  background: center / 28px no-repeat;
}

/* 图2 红框：音波（文字模式）→ 键盘（按住说话模式） */
.tool .ico-voice {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23111111' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M11 8.5c1.6 1.4 1.6 5.6 0 7'/%3E%3Cpath d='M13.5 6c2.6 2.2 2.6 9.8 0 12'/%3E%3Cpath d='M16 3.8c3.6 3 3.6 13.4 0 16.4'/%3E%3C/svg%3E");
}

.tool .ico-voice.kb {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23111111' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='2.5' y='5.5' width='19' height='13' rx='2'/%3E%3Cpath d='M6 9.2h.01M10 9.2h.01M14 9.2h.01M18 9.2h.01M6 12.5h.01M10 12.5h.01M14 12.5h.01M18 12.5h.01M8.5 15.5h7'/%3E%3C/svg%3E");
}

.tool .ico-emoji {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23111111' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M8.5 10h.01M15.5 10h.01M8.2 14.5c1.2 1.4 2.6 2 3.8 2s2.6-.6 3.8-2'/%3E%3C/svg%3E");
}

.tool .ico-plus {
  border-radius: 50%;
  box-sizing: border-box;
  border: 1.55px solid #111;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23111111' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M12 7v10M7 12h10'/%3E%3C/svg%3E");
  background-size: 17px;
}

.tool.plus.on .ico-plus {
  border-color: #07c160;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%2307c160' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M12 7v10M7 12h10'/%3E%3C/svg%3E");
}

.field {
  flex: 1;
  min-width: 0;
  height: 36px;
  padding: 0 12px;
  border-radius: 4px;
  border: none;
  background: #fff;
  font-size: 16px;
  line-height: 36px;
  color: #111;
  outline: none;
}

.hold {
  flex: 1;
  min-width: 0;
  height: 36px;
  padding: 0 12px;
  border-radius: 4px;
  border: none;
  background: #fff;
  font-size: 16px;
  font-weight: 500;
  letter-spacing: 0.5px;
  color: #111;
  cursor: pointer;
  user-select: none;
  -webkit-user-select: none;
  touch-action: none;
}

.hold:active {
  background: #ececec;
}

.send {
  flex: none;
  border: none;
  background: #07c160;
  color: #fff;
  font-size: 15px;
  font-weight: 650;
  padding: 7px 12px;
  border-radius: 4px;
  cursor: pointer;
}

.attach {
  padding: 0;
  background: #f7f7f7;
  border-top: 0.5px solid rgba(0, 0, 0, 0.08);
  min-height: 0;
}

.attach-files {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.file-tile {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px;
  border: none;
  border-radius: 12px;
  background: #fff;
  text-align: left;
  cursor: pointer;
}

.file-tile .ps-ico {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  flex-shrink: 0;
  background: #ececec center / 20px no-repeat;
}

.file-tile .ps-ico.file {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23333' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V9l-5-6z'/%3E%3Cpath d='M14 3v6h6'/%3E%3C/svg%3E");
}

.file-tile strong {
  display: block;
  font-size: 15px;
  color: #111;
  font-weight: 500;
}

.file-tile em {
  display: block;
  margin-top: 2px;
  font-style: normal;
  font-size: 12px;
  color: #8a8a8a;
}

.att-back {
  display: block;
  width: 100%;
  text-align: left;
  border: none;
  background: transparent;
  color: #576b95;
  font-size: 14px;
  padding: 2px 2px 10px;
  cursor: pointer;
}

.multi-bar {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  background: #f7f7f7;
  border-top: 0.5px solid rgba(0, 0, 0, 0.08);
  padding: 6px 4px 10px;
}

.multi-bar button {
  border: none;
  background: transparent;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  color: #111;
  padding: 6px 0;
  cursor: pointer;
}

.multi-bar button:disabled {
  opacity: 0.35;
}

.multi-bar i {
  font-style: normal;
  font-size: 20px;
  line-height: 1.2;
}

.multi-bar span {
  font-size: 11px;
  color: #666;
}

.toast {
  position: absolute;
  left: 50%;
  bottom: 88px;
  transform: translateX(-50%);
  margin: 0;
  padding: 8px 16px;
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.72);
  color: #fff;
  font-size: 13px;
  z-index: 40;
  pointer-events: none;
  white-space: nowrap;
}

.row.me {
  justify-content: flex-end;
}

.row.me .col {
  align-items: flex-end;
}
</style>
