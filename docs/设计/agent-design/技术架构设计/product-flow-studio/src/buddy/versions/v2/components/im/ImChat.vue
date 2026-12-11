<script setup lang="ts">
/**
 * PC · IM 聊天主区 — 微信式左右头像 · 右键多选转发 · 输入区下 SOP 悬浮
 */
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { imStore as im } from '../../mock/im'
import { useImLive } from '../../mock/im/use-im-live'
import { v2Store as s } from '../../mock/store'
import type { ImMessage } from '../../mock/im/types'
import WorkRecordAttachList from '../WorkRecordAttachList.vue'
import PlusIconGrid from '../PlusIconGrid.vue'
import type { PlusGridItem } from '../PlusIconGrid.vue'
import VoiceCallOverlay from './VoiceCallOverlay.vue'
import ImAndonCard from './ImAndonCard.vue'
import ImAndonOfferCard from './ImAndonOfferCard.vue'
import ImMatterTimeline from './ImMatterTimeline.vue'
import ImMsgReadReceipt from './ImMsgReadReceipt.vue'

const listEl = ref<HTMLElement | null>(null)
const voiceMode = ref(false)
const { liveMessages } = useImLive()
const imUiRev = im.imUiRev

const canForward = computed(() => im.selectedMsgIds.value.length > 0)
const hasAssistantBind = computed(() => im.isAiPush(im.activeConv.value))
const lifecycleLabel = computed(() => im.progressTag(im.activeConv.value!) || '')
const andonState = computed(() => im.findAndon(im.activeConv.value))
const andonUnclaimed = computed(() => !!andonState.value && !andonState.value.ownerId)
const hasDraft = computed(() => !!im.imDraft.value.trim())

const plusItems = computed<PlusGridItem[]>(() => {
  const items: PlusGridItem[] = [
    { id: 'album', label: '图片', ico: 'album', onClick: () => im.pickAttachAlbum() },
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

watch(
  () => liveMessages.value.length,
  async () => {
    await nextTick()
    if (listEl.value) listEl.value.scrollTop = listEl.value.scrollHeight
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

watch(
  () => im.activeConvId.value,
  () => {
    voiceMode.value = false
  },
)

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

function forwardCard() {
  const c = im.activeConv.value
  if (!c?.matterId) return
  im.openForward(`任务卡片：${c.matterTitle}`, c.matterId, c.matterTitle)
}

function onForwardSelected() {
  if (!canForward.value) {
    im.showToast('请先选择要转发的消息')
    return
  }
  im.forwardSelected()
}

function onContext(e: MouseEvent, m: ImMessage) {
  e.preventDefault()
  im.openCtxMenu(m.id, e.clientX, e.clientY)
}

function onBubbleClick(m: ImMessage) {
  if (im.selectMode.value) im.toggleSelect(m.id)
}

function onDocClick() {
  im.closeCtx()
}

onMounted(() => document.addEventListener('click', onDocClick))
onUnmounted(() => document.removeEventListener('click', onDocClick))
</script>

<template>
  <div class="im-chat" :data-im-rev="imUiRev" @click="im.closeCtx()">
    <header class="bar">
      <div>
        <h2>{{ im.activeConv.value?.title }}</h2>
        <p v-if="im.activeConv.value?.matterTitle" class="matter">
          事项 · {{ im.activeConv.value.matterTitle }}
          <template v-if="hasAssistantBind"> · {{ lifecycleLabel }}</template>
        </p>
      </div>
      <div class="acts">
        <button
          v-if="hasAssistantBind"
          type="button"
          class="bridge"
          @click.stop="im.returnToAssistant()"
        >
          回到助理
        </button>
        <button
          v-if="hasAssistantBind"
          type="button"
          class="bridge on"
          @click.stop="im.askAssistantWithCore()"
        >
          同步事件状态
        </button>
        <button
          v-if="im.activeConv.value?.kind === 'group'"
          type="button"
          @click.stop="im.groupPanelOpen.value = !im.groupPanelOpen.value"
        >
          群资料
        </button>
        <button
          v-if="im.activeConv.value?.matterId"
          type="button"
          @click.stop="forwardCard"
        >
          转发任务卡
        </button>
      </div>
    </header>

    <div v-if="hasAssistantBind" class="action-strip">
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
      <em class="strip-hint">催办 / 补材料 / 回写 → 任务卡上 · 警告不挡步骤</em>
    </div>

    <div
      v-if="im.activeConv.value?.lifecycle === 'timeout_abnormal' || andonUnclaimed"
      class="hang-banner"
      role="status"
    >
      <strong>{{ andonUnclaimed && im.activeConv.value?.lifecycle !== 'timeout_abnormal' ? '待认领' : '超时异常' }}</strong>
      <span v-if="andonUnclaimed && im.activeConv.value?.lifecycle !== 'timeout_abnormal'">
        异常卡未认领 · 全员可见 · 请先认领再现场确认
      </span>
      <span v-else>
        卡点未消 · 全员可见 · 步骤仍可继续 · 过程已记入行政存档
      </span>
    </div>

    <div
      v-if="im.awaitingRewrite(im.activeConv.value)"
      class="rewrite-banner"
      role="status"
    >
      <strong>待回写结案</strong>
      <span>现场核实不是办结。请在任务卡点「回写」，清算后才会进入解散。</span>
    </div>

    <ImMatterTimeline />

    <div
      v-if="im.selectMode.value"
      class="select-bar"
    >
      <span>已选 {{ im.selectedCount.value }} 条</span>
      <button
        type="button"
        class="primary"
        :disabled="!canForward"
        @click="onForwardSelected"
      >
        转发
      </button>
      <button type="button" @click="im.exitSelectMode()">完成</button>
    </div>

    <div ref="listEl" class="msgs">
      <div
        v-for="m in liveMessages"
        :key="m.id"
        class="row"
        :data-mid="m.id"
        :class="{
          me: isMe(m) && m.kind !== 'system',
          sys: m.kind === 'system',
          pick: im.selectMode.value && im.selectedMsgIds.value.includes(m.id),
          'im-flash': m.id === im.focusImMsgId.value,
        }"
        @click="onBubbleClick(m)"
        @contextmenu="onContext($event, m)"
      >
        <label v-if="im.selectMode.value && m.kind !== 'system'" class="chk" @click.stop>
          <input
            type="checkbox"
            :checked="im.selectedMsgIds.value.includes(m.id)"
            @change="im.toggleSelect(m.id)"
          />
        </label>

        <div
          v-if="m.kind !== 'system' && !isMe(m)"
          class="avatar"
        >
          {{ who(m.fromId).slice(0, 1) }}
        </div>

        <div class="col" :class="{ end: isMe(m) && m.kind !== 'system' }">
          <span v-if="showName(m)" class="from">{{ who(m.fromId) }}</span>

          <div
            v-if="m.kind === 'system'"
            class="system"
          >
            {{ m.text }}
          </div>

          <div
            v-else-if="m.kind === 'ai_open'"
            class="bubble ai"
            :class="{ warn: m.crossDomainWarn }"
          >
            <div class="ai-tag">Buddy AI</div>
            <p class="body">{{ m.text }}</p>
          </div>

          <div
            v-else-if="m.kind === 'image'"
            class="bubble media"
            :class="{ me: isMe(m) }"
          >
            <img :src="m.imageUrl" :alt="m.text" />
            <p class="cap">{{ m.text }}</p>
            <i v-if="m.forwarded" class="fwd-tag">转发</i>
          </div>

          <div
            v-else-if="m.kind === 'file'"
            class="bubble file"
            :class="{ me: isMe(m) }"
          >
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
            :class="{ me: isMe(m), warn: m.crossDomainWarn }"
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
            <ImAndonCard :msg="m" />
          </div>

          <div v-else-if="m.kind === 'andon_offer' && m.reassignOffer" class="bubble ticket">
            <ImAndonOfferCard :msg="m" />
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
            class="bubble record-pack"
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
              >共 {{ m.recordCount || m.recordItems?.length || 0 }} 条 · 点击查看完整</span
            >
          </div>

          <div
            v-else
            class="bubble text"
            :class="{ me: isMe(m) }"
          >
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

    <div
      v-if="im.attachPanelOpen.value"
      class="attach-backdrop"
      aria-hidden="true"
      @click="im.closeAttachPanel()"
    />

    <div class="dock" @click.stop>
      <!-- PC 桌面 IM：一体输入卡（工具条在内 · 对齐微信 PC / 飞书） -->
      <form class="composer-card" @submit.prevent="onSend">
        <button
          v-if="voiceMode"
          type="button"
          class="hold"
          @pointerdown.prevent="im.showToast('按住说话（演示）')"
        >
          按住 说话
        </button>
        <textarea
          v-else
          v-model="im.imDraft.value"
          class="field"
          rows="4"
          maxlength="500"
          :placeholder="`发消息给 ${im.activeConv.value?.title ?? ''}…`"
          @keydown.enter.exact.prevent="onSend"
          @focus="im.closeAttachPanel()"
        />

        <div class="toolbar">
          <button
            type="button"
            class="tool emoji"
            title="表情"
            @click="im.showToast('表情（演示）')"
          >
            <span class="ico-emoji" aria-hidden="true" />
          </button>
          <button
            type="button"
            class="tool plus"
            :class="{ on: im.attachPanelOpen.value }"
            title="更多"
            @click="im.toggleAttachPanel()"
          >
            <span class="ico-plus" aria-hidden="true" />
          </button>
          <button
            type="button"
            class="tool voice"
            :title="voiceMode ? '切换键盘' : '语音输入'"
            @click="toggleVoiceMode"
          >
            <span class="ico-voice" :class="{ kb: voiceMode }" aria-hidden="true" />
          </button>

          <span class="toolbar-spacer" aria-hidden="true" />

          <button
            v-if="hasDraft && !voiceMode"
            type="submit"
            class="send"
          >
            发送
          </button>
          <span v-else class="send-hint">Enter 发送</span>
        </div>
      </form>

      <div v-if="im.attachPanelOpen.value" class="attach">
        <template v-if="im.attachSheetView.value === 'root'">
          <PlusIconGrid :items="plusItems" variant="pc" />
        </template>
        <WorkRecordAttachList
          v-else-if="im.attachSheetView.value === 'records'"
          mode="im"
          @back="im.attachSheetView.value = 'root'"
          @pick="s.sendWorkRecordFromAttach"
        />
        <template v-else>
          <div class="attach-sub-h">
            <button type="button" class="back" @click="im.attachSheetView.value = 'root'">‹</button>
            <strong>选择文件</strong>
          </div>
          <div class="attach-files">
            <button
              v-for="f in im.MOCK_UPLOAD_FILES"
              :key="f.id"
              type="button"
              class="file-tile"
              @click="im.sendMockFile(f.id)"
            >
              <span class="ps-ico file" aria-hidden="true" />
              <strong>{{ f.fileName }}</strong>
              <em>{{ f.fileSize }}</em>
            </button>
          </div>
        </template>
      </div>
    </div>

    <div
      v-if="im.ctxMenu.value"
      class="ctx"
      :style="{ left: im.ctxMenu.value.x + 'px', top: im.ctxMenu.value.y + 'px' }"
      @click.stop
    >
      <button type="button" @click="im.ctxForward()">转发</button>
      <button type="button" @click="im.ctxEnterSelect()">多选</button>
    </div>

    <div
      v-if="im.recordDetail.value"
      class="rec-mask"
      @click.self="im.closeRecordDetail()"
    >
      <div class="rec-panel" @click.stop>
        <header>
          <strong>{{ im.recordDetail.value.recordFrom || '会话' }}的聊天记录</strong>
          <button type="button" @click="im.closeRecordDetail()">×</button>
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
      <div class="andon-pick-card" role="dialog" aria-label="指定接应人">
        <strong>指定接应人</strong>
        <p class="pick-lead">不在本群的人会由 Buddy AI 拉入并 @ 接应；确认后才转移责任。短信/外呼只在临近或超时才发。</p>
        <button
          v-for="p in im.andonReassignTargets(im.activeConv.value)"
          :key="p.id"
          type="button"
          @click="im.reassignAndon(p.id)"
        >
          {{ p.name }} · {{ p.title
          }}{{
            im.activeConv.value && !im.isInAndonGroup(im.activeConv.value, p.id) ? ' · 将拉入本群' : ''
          }}
        </button>
        <button type="button" class="ghost" @click="im.closeAndonReassign()">取消</button>
      </div>
    </div>

    <div v-if="im.andonRejectOpen.value" class="andon-pick" @click.self="im.closeAndonReject()">
      <div class="andon-pick-card" role="dialog" aria-label="拒绝转派">
        <strong>拒绝接应</strong>
        <p class="pick-lead">原因会回传给发起人，并写入档案。</p>
        <textarea
          v-model="im.andonRejectReason.value"
          rows="3"
          placeholder="例如：线边盘点中，30 分钟后才能接"
        />
        <button type="button" class="primary" @click="im.rejectAndonOffer()">提交拒绝</button>
        <button type="button" class="ghost" @click="im.closeAndonReject()">取消</button>
      </div>
    </div>

    <div v-if="im.andonTimeoutNoteOpen.value" class="andon-pick" @click.self="im.closeAndonTimeoutNote()">
      <div class="andon-pick-card" role="dialog" aria-label="补充超时未接理由">
        <strong>补充超时未接理由</strong>
        <p class="pick-lead">本轮转派已作废，不能再接受。理由写入个人异常档，供行政统计，不恢复责任。</p>
        <textarea
          v-model="im.andonTimeoutNote.value"
          rows="3"
          placeholder="例如：当时在另一条线抢修，未看到站内通知"
        />
        <button type="button" class="primary" @click="im.submitAndonTimeoutNote()">提交理由</button>
        <button type="button" class="ghost" @click="im.closeAndonTimeoutNote()">取消</button>
      </div>
    </div>

    <VoiceCallOverlay />
  </div>
</template>

<style scoped>
.im-chat {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  position: relative;
  background: #ededed;
}

.bar {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 16px;
  border-bottom: 1px solid rgba(55, 75, 80, 0.08);
  background: #fff;
}

.bar h2 {
  margin: 0;
  font-size: 15px;
  color: #111;
}

.matter {
  margin: 4px 0 0;
  font-size: 11px;
  color: #5a6670;
}

.acts {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  justify-content: flex-end;
}

.acts button,
.action-strip button,
.select-bar button {
  padding: 5px 10px;
  border-radius: 7px;
  border: 1px solid rgba(55, 75, 80, 0.14);
  background: #fff;
  font-size: 11px;
  color: #1a2228;
  cursor: pointer;
}

.acts button.bridge {
  border-color: rgba(42, 111, 160, 0.35);
  color: #2a6fa0;
}

.acts button.bridge.on {
  background: #2a6fa0;
  border-color: #2a6fa0;
  color: #fff;
}

.acts button:hover,
.action-strip button:hover {
  background: rgba(45, 154, 127, 0.1);
}

.action-strip {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  background: #fff;
  border-bottom: 1px solid rgba(55, 75, 80, 0.06);
}

.action-strip button.warn {
  color: #a03a1a;
  border-color: rgba(196, 92, 38, 0.4);
}

.action-strip button:disabled {
  opacity: 0.4;
}

.action-strip .strip-hint {
  margin-left: 4px;
  font-style: normal;
  font-size: 11px;
  color: #8a969e;
}

.hang-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px 12px;
  padding: 10px 16px;
  background: linear-gradient(90deg, #fff6ef, #fffaf6);
  border-bottom: 1px solid rgba(196, 92, 38, 0.22);
  color: #6b3a22;
  font-size: 12px;
  line-height: 1.45;
}

.hang-banner strong {
  flex-shrink: 0;
  padding: 2px 8px;
  border-radius: 999px;
  background: #c45c26;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
}

.rewrite-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px 12px;
  padding: 10px 16px;
  background: #eef7f4;
  border-bottom: 1px solid rgba(45, 154, 127, 0.2);
  color: #1a5c4c;
  font-size: 12px;
  line-height: 1.45;
}

.rewrite-banner strong {
  flex-shrink: 0;
  padding: 2px 8px;
  border-radius: 999px;
  background: #2d9a7f;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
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

.select-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 16px;
  background: #e8f4ef;
  font-size: 12px;
  color: #1a5c4c;
}

.select-bar .primary {
  background: #2d9a7f;
  color: #fff;
  border-color: #2d9a7f;
}

.select-bar .primary:disabled {
  opacity: 0.45;
}

.msgs {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 14px 16px 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  max-width: 100%;
}

.row.sys {
  justify-content: center;
}

.row.pick .bubble {
  box-shadow: 0 0 0 2px rgba(45, 154, 127, 0.45);
}

.chk {
  flex: none;
  margin-top: 8px;
}

.avatar {
  width: 36px;
  height: 36px;
  border-radius: 4px;
  background: #2d9a7f;
  color: #fff;
  font-size: 13px;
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
  max-width: min(520px, calc(100% - 52px));
  min-width: 0;
}

.col.end {
  align-items: flex-end;
  margin-left: auto;
}

.from {
  font-size: 11px;
  color: #6a757e;
  margin: 0 4px 4px;
}

.system {
  font-size: 12px;
  color: #7a868f;
  text-align: center;
  padding: 2px 8px;
  max-width: 92%;
}

.bubble {
  padding: 10px 12px;
  border-radius: 4px;
  background: #fff;
  border: none;
  color: #111;
  box-shadow: none;
}

.bubble.me {
  background: #95ec69;
}

.bubble.ai {
  background: #eaf4ff;
  border-color: rgba(40, 100, 160, 0.22);
  max-width: 100%;
}

.bubble.warn {
  box-shadow: inset 0 0 0 1px rgba(196, 92, 38, 0.45);
}

.ai-tag {
  font-size: 11px;
  font-weight: 700;
  color: #2a6fa0;
  margin-bottom: 6px;
}

.body {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.55;
  color: #111;
  white-space: pre-wrap;
  word-break: break-word;
}

.bubble.media {
  padding: 6px;
  max-width: 260px;
}

.bubble.media img {
  display: block;
  width: 100%;
  border-radius: 8px;
  background: #eef2f1;
}

.cap {
  margin: 6px 4px 2px;
  font-size: 12px;
  color: #3d4a54;
}

.bubble.file {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 200px;
}

.file-ico {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  background: #2d9a7f;
  color: #fff;
  font-size: 10px;
  font-weight: 700;
  display: grid;
  place-items: center;
  flex: none;
}

.file-meta strong {
  display: block;
  font-size: 13px;
  color: #111;
}

.file-meta small {
  font-size: 11px;
  color: #6a757e;
}

.bubble.card {
  min-width: 220px;
  background: #fffdf8;
  border-color: rgba(196, 140, 38, 0.28);
  padding: 0;
  overflow: hidden;
  cursor: default;
}

.bubble.card .card-body {
  padding: 10px 12px 8px;
  cursor: pointer;
}

.card-h {
  font-size: 11px;
  font-weight: 700;
  color: #a06a12;
  margin-bottom: 4px;
}

.bubble.card strong {
  display: block;
  font-size: 13px;
  color: #111;
}

.bubble.card em {
  display: block;
  margin-top: 2px;
  font-style: normal;
  font-size: 11px;
  color: #c45c26;
}

.bubble.card p {
  margin: 6px 0 0;
  font-size: 12px;
  color: #3d4a54;
}

.card-go {
  display: inline-block;
  margin-top: 8px;
  font-size: 11px;
  font-weight: 650;
  color: #2a6fa0;
}

.card-acts {
  display: flex;
  gap: 6px;
  padding: 8px 10px 10px;
  border-top: 1px solid rgba(196, 140, 38, 0.16);
  background: rgba(255, 250, 240, 0.9);
}

.card-acts button {
  flex: 1;
  padding: 6px 0;
  border-radius: 7px;
  border: 1px solid rgba(55, 75, 80, 0.14);
  background: #fff;
  font-size: 12px;
  font-weight: 600;
  color: #1a2228;
  cursor: pointer;
}

.card-acts button.primary {
  background: #2d9a7f;
  border-color: #2d9a7f;
  color: #fff;
}

.card-acts button:hover {
  filter: brightness(0.97);
}

.bubble.ticket {
  padding: 0;
  background: transparent;
  box-shadow: none;
  border: none;
  overflow: visible;
}

.andon-pick {
  position: absolute;
  inset: 0;
  z-index: 80;
  background: rgba(20, 28, 32, 0.28);
  display: grid;
  place-items: center;
}

.andon-pick-card {
  width: min(320px, 92%);
  padding: 14px;
  border-radius: 12px;
  background: #fff;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.andon-pick-card strong {
  font-size: 14px;
}

.pick-lead {
  margin: 0;
  font-size: 12px;
  line-height: 1.45;
  color: #6a757e;
}

.andon-pick-card textarea {
  width: 100%;
  box-sizing: border-box;
  padding: 8px;
  border-radius: 8px;
  border: 1px solid rgba(55, 75, 80, 0.16);
  font: inherit;
  font-size: 13px;
  resize: vertical;
}

.andon-pick-card .primary {
  background: #2d9a7f;
  border-color: #2d9a7f;
  color: #fff;
  text-align: center;
}

.andon-pick-card button {
  padding: 8px 10px;
  border-radius: 8px;
  border: 1px solid rgba(55, 75, 80, 0.14);
  background: #f7f9f8;
  cursor: pointer;
  text-align: left;
}

.andon-pick-card .ghost {
  background: transparent;
  text-align: center;
  color: #5a6b72;
}

.bubble.close-sug {
  min-width: 240px;
  max-width: 320px;
  background: linear-gradient(180deg, #f3faf7 0%, #fff 72%);
  border: 1px solid rgba(45, 154, 127, 0.3);
  border-radius: 14px;
  padding: 12px 14px 14px;
}

.bubble.close-sug .ai-tag {
  font-size: 11px;
  font-weight: 650;
  color: #1a6b56;
  margin-bottom: 6px;
}

.cs-title {
  display: block;
  font-size: 14px;
  font-weight: 650;
  color: #1a2428;
  line-height: 1.35;
}

.cs-status {
  margin: 4px 0 0;
  font-size: 12px;
  color: #1a8f6a;
}

.cs-block {
  margin-top: 8px;
  padding: 8px 10px;
  border-radius: 8px;
  background: rgba(26, 143, 106, 0.06);
}

.cs-k {
  display: block;
  font-size: 11px;
  color: #6a7880;
  margin-bottom: 2px;
}

.cs-v {
  margin: 0;
  font-size: 13px;
  line-height: 1.45;
  color: #1a2428;
  word-break: break-word;
}

.cs-hint {
  margin: 8px 0 0;
  font-size: 11px;
  line-height: 1.4;
  color: #8a969c;
}

.close-acts {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 12px;
}

.close-acts button {
  width: 100%;
  padding: 9px 12px;
  border-radius: 8px;
  border: 1px solid transparent;
  font-size: 13px;
  font-weight: 600;
  line-height: 1.2;
  white-space: nowrap;
  cursor: pointer;
}

.close-acts button.primary {
  background: #1a8f6a;
  border-color: #1a8f6a;
  color: #fff;
}

.close-acts button.ghost {
  background: #fff;
  border-color: rgba(55, 75, 80, 0.16);
  color: #3a4a50;
}

.bubble.call-sum {
  min-width: 260px;
  max-width: 360px;
  background: linear-gradient(180deg, #f3faf7 0%, #fff 70%);
  border: 1px solid rgba(45, 154, 127, 0.28);
  border-radius: 14px;
  padding: 12px 14px;
}

.bubble.call-sum.pending {
  box-shadow: 0 0 0 2px rgba(45, 154, 127, 0.12);
}

.bubble.call-sum .card-h {
  color: #1a6b56;
}

.bubble.call-sum strong {
  display: block;
  margin-bottom: 8px;
  font-size: 14px;
  color: #111;
}

.sum-label {
  margin: 8px 0 4px !important;
  font-size: 11px !important;
  font-weight: 700;
  color: #5a6670 !important;
}

.bubble.call-sum ul {
  margin: 0;
  padding-left: 1.1em;
  font-size: 12.5px;
  color: #2f3a44;
  line-height: 1.45;
}

.bubble.call-sum li + li {
  margin-top: 3px;
}

.tx {
  margin-top: 10px;
  font-size: 12px;
  color: #5a6670;
}

.tx summary {
  cursor: pointer;
  font-weight: 650;
  color: #2a6fa0;
}

.tx p {
  margin: 6px 0 0 !important;
  font-size: 12px !important;
  color: #3d4a54 !important;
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
  padding: 9px 10px;
  font-size: 13px;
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
  margin: 10px 0 0 !important;
  font-size: 12px !important;
  color: #1a6b56 !important;
  font-weight: 650;
}

.fwd-tag {
  display: inline-block;
  margin-top: 6px;
  font-style: normal;
  font-size: 10px;
  color: #6a757e;
  padding: 1px 5px;
  border-radius: 3px;
  background: rgba(0, 0, 0, 0.06);
}

.bubble.record-pack {
  min-width: 240px;
  max-width: 320px;
  background: #fffdf8;
  border-color: rgba(196, 140, 38, 0.28);
  cursor: pointer;
}

.rec-lines {
  list-style: none;
  margin: 8px 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.rec-lines li {
  font-size: 12.5px;
  line-height: 1.45;
  color: #2f3d48;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.rec-lines b {
  font-weight: 650;
  color: #2a6fa0;
}

.rec-fallback {
  margin: 6px 0 0;
  font-size: 12px;
  color: #5a6670;
  white-space: pre-wrap;
}

.rec-more {
  display: block;
  margin-top: 8px;
  padding-top: 6px;
  border-top: 1px solid rgba(55, 75, 80, 0.08);
  font-size: 11px;
  color: #8a949c;
}

.rec-mask {
  position: absolute;
  inset: 0;
  z-index: 40;
  background: rgba(20, 28, 32, 0.35);
  display: grid;
  place-items: center;
}

.rec-panel {
  width: min(420px, 92%);
  max-height: 70%;
  overflow: auto;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 16px 40px rgba(20, 40, 50, 0.2);
}

.rec-panel header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  border-bottom: 1px solid rgba(55, 75, 80, 0.1);
  position: sticky;
  top: 0;
  background: #fff;
}

.rec-panel header strong {
  font-size: 14px;
  color: #111;
}

.rec-panel header button {
  border: none;
  background: transparent;
  font-size: 18px;
  cursor: pointer;
  color: #5a6670;
}

.rec-panel ul {
  list-style: none;
  margin: 0;
  padding: 8px 0 12px;
}

.rec-panel li {
  padding: 10px 14px;
  border-bottom: 1px solid rgba(55, 75, 80, 0.06);
  font-size: 13px;
  color: #1a2228;
  line-height: 1.45;
}

.rec-panel li b {
  display: block;
  font-size: 12px;
  color: #2a6fa0;
  margin-bottom: 3px;
}

.attach-backdrop {
  position: absolute;
  inset: 0;
  z-index: 8;
  background: transparent;
  cursor: default;
}

.attach {
  margin-top: 8px;
  padding: 0;
  background: #f7f7f7;
  border: 1px solid rgba(0, 0, 0, 0.05);
  border-radius: 10px;
  min-height: 0;
  overflow: hidden;
}

.attach-files {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 200px;
  overflow: auto;
}

.file-tile {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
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
  flex: 1;
  min-width: 0;
  font-size: 13px;
  color: #111;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-tile em {
  flex: none;
  font-style: normal;
  font-size: 11px;
  color: #8a8a8a;
}

.attach-sub-h {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
}

.attach-sub-h .back {
  border: none;
  background: transparent;
  font-size: 20px;
  line-height: 1;
  color: #576b95;
  cursor: pointer;
  padding: 0 4px;
}

.attach-sub-h strong {
  font-size: 13px;
  color: #1a2228;
}

.dock {
  position: relative;
  z-index: 9;
  padding: 10px 14px 14px;
  background: #f3f3f3;
  border-top: 0.5px solid rgba(0, 0, 0, 0.08);
}

/* 一体输入卡：上文本 · 下工具条（微信 PC / 飞书桌面范式） */
.composer-card {
  display: flex;
  flex-direction: column;
  margin: 0;
  padding: 0;
  background: #fff;
  border: 1px solid rgba(0, 0, 0, 0.06);
  border-radius: 10px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
  overflow: hidden;
}

.field {
  flex: 1;
  width: 100%;
  min-height: 128px;
  max-height: 200px;
  height: 128px;
  margin: 0;
  padding: 14px 16px 8px;
  border: none;
  border-radius: 0;
  background: transparent;
  font-size: 14px;
  line-height: 1.55;
  color: #1a1a1a;
  outline: none;
  resize: none;
  box-sizing: border-box;
  font-family: inherit;
}

.field::placeholder {
  color: #b0b0b0;
}

.hold {
  flex: 1;
  width: 100%;
  min-height: 128px;
  height: 128px;
  margin: 0;
  padding: 0;
  border: none;
  border-radius: 0;
  background: #fafafa;
  font-size: 15px;
  font-weight: 500;
  letter-spacing: 0.5px;
  color: #1a1a1a;
  cursor: pointer;
  user-select: none;
}

.hold:active {
  background: #f0f0f0;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 4px 8px 8px;
  min-height: 40px;
  box-sizing: border-box;
}

.toolbar-spacer {
  flex: 1;
  min-width: 8px;
}

.tool {
  width: 34px;
  height: 34px;
  border: none;
  border-radius: 8px;
  background: transparent;
  padding: 0;
  flex: none;
  display: grid;
  place-items: center;
  cursor: pointer;
  transition: background 0.12s ease;
}

.tool:hover {
  background: rgba(0, 0, 0, 0.05);
}

.tool .ico-voice,
.tool .ico-emoji,
.tool .ico-plus {
  width: 22px;
  height: 22px;
  display: block;
  background: center / 20px no-repeat;
}

.tool .ico-voice {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23555555' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 3a3 3 0 00-3 3v6a3 3 0 006 0V6a3 3 0 00-3-3z'/%3E%3Cpath d='M5 11a7 7 0 0014 0M12 18v3'/%3E%3C/svg%3E");
}

.tool .ico-voice.kb {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23555555' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='2.5' y='5.5' width='19' height='13' rx='2'/%3E%3Cpath d='M6 9.2h.01M10 9.2h.01M14 9.2h.01M18 9.2h.01M6 12.5h.01M10 12.5h.01M14 12.5h.01M18 12.5h.01M8.5 15.5h7'/%3E%3C/svg%3E");
}

.tool .ico-emoji {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23555555' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M8.5 10h.01M15.5 10h.01M8.2 14.5c1.2 1.4 2.6 2 3.8 2s2.6-.6 3.8-2'/%3E%3C/svg%3E");
}

.tool .ico-plus {
  border: none;
  border-radius: 0;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23555555' stroke-width='1.8' stroke-linecap='round'%3E%3Cpath d='M12 5v14M5 12h14'/%3E%3C/svg%3E");
  background-size: 20px;
}

.tool.plus.on {
  background: rgba(7, 193, 96, 0.1);
}

.tool.plus.on .ico-plus {
  border: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%2307c160' stroke-width='1.8' stroke-linecap='round'%3E%3Cpath d='M12 5v14M5 12h14'/%3E%3C/svg%3E");
}

.send {
  flex: none;
  border: none;
  background: #07c160;
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  padding: 6px 16px;
  border-radius: 6px;
  cursor: pointer;
  letter-spacing: 0.02em;
}

.send:hover {
  background: #06ad56;
}

.send-hint {
  flex: none;
  font-size: 12px;
  color: #c0c0c0;
  padding: 0 6px;
  user-select: none;
}

.ctx {
  position: fixed;
  z-index: 80;
  min-width: 120px;
  padding: 6px;
  border-radius: 10px;
  background: #fff;
  border: 1px solid rgba(55, 75, 80, 0.12);
  box-shadow: 0 12px 28px rgba(40, 60, 70, 0.18);
  display: flex;
  flex-direction: column;
}

.ctx button {
  text-align: left;
  padding: 10px 12px;
  border: none;
  background: transparent;
  border-radius: 8px;
  font-size: 13px;
  color: #1a2228;
  cursor: pointer;
}

.ctx button:hover {
  background: rgba(45, 154, 127, 0.12);
}
</style>
