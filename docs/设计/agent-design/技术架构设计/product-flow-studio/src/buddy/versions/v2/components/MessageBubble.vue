<script setup lang="ts">
/**
 * 多模态气泡 — 文本 / 语音 / 图片 / 结构化助理卡 / 协同建议
 * 助理长文按同步·叙事·待办分层，避免整屏纯文本难读
 */
import { computed } from 'vue'
import type { ChatMessage } from '../mock/types'
import { v2Store as s } from '../mock/store'
import { imStore as im } from '../mock/im'
import { parseAssistantText, type AssistBlock } from './assistantLayout'

const props = defineProps<{
  message: ChatMessage
  /** ios = 手机圆角灰泡；pc = 桌面绿/白泡 */
  tone?: 'pc' | 'ios'
}>()

const isAssistantText = computed(
  () =>
    (props.message.role === 'assistant' || props.message.role === 'system') &&
    props.message.modality !== 'voice' &&
    props.message.modality !== 'image',
)

const blocks = computed<AssistBlock[]>(() => {
  if (!isAssistantText.value) return []
  return parseAssistantText(props.message.text)
})

const structured = computed(
  () =>
    blocks.value.some((b) => b.type === 'sync' || b.type === 'story' || b.type === 'task'),
)

function openMatterIm(matterTitle?: string) {
  if (matterTitle) s.openImForMatterTitle(matterTitle)
  else s.openIm()
}

const liveCollab = computed(() => {
  const sug = props.message.collabSuggest
  if (!sug) return null
  return im.resolveCollabSuggest(sug)
})

const collabGroupTitle = computed(() => {
  const sug = liveCollab.value
  if (!sug) return ''
  if (sug.actionMode === 'return' && sug.returnConvId) {
    const c = im.conversations.value.find((x) => x.id === sug.returnConvId)
    if (c?.title) return c.title
  }
  return sug.groupTitle || ''
})

const collabPeople = computed(() => {
  const ids = liveCollab.value?.stakeholderIds ?? []
  return ids.map((id) => im.contactById(id)?.name ?? id).join('、')
})

const collabHeader = computed(() => {
  const sug = liveCollab.value
  if (!sug) return ''
  if (sug.actionMode === 'return') return '建议回到协同群'
  if (sug.scene === 'challenge') return '建议锁事锁人对质'
  if (sug.scene === 'trace') return '建议锁事锁人追责'
  if (sug.scene === 'andon') return '建议锁事锁人处理异常'
  return '建议锁事锁人协同'
})
</script>

<template>
  <div
    class="bubble"
    :class="[
      message.role,
      tone || 'pc',
      message.modality || 'text',
      { structured: isAssistantText && structured },
    ]"
  >
    <template v-if="message.modality === 'voice'">
      <div class="voice-row">
        <span class="mic" aria-hidden="true">音</span>
        <span class="wave" aria-hidden="true">
          <i /><i /><i /><i /><i />
        </span>
        <span class="sec">{{ (message.voiceSec ?? 2).toFixed(1) }}″</span>
      </div>
      <p class="transcript">{{ message.text }}</p>
    </template>

    <template v-else-if="message.modality === 'image'">
      <div class="img-wrap">
        <img :src="message.imageUrl" :alt="message.text" />
        <span class="src-tag">
          {{ message.imageSource === 'camera' ? '拍照' : '相册' }}
        </span>
      </div>
      <p class="caption">{{ message.text }}</p>
    </template>

    <!-- 助理：结构化版式 -->
    <div v-else-if="isAssistantText" class="assist">
      <template v-for="(b, i) in blocks" :key="i">
        <p v-if="b.type === 'lead'" class="lead">{{ b.text }}</p>

        <article v-else-if="b.type === 'sync'" class="card sync" :class="b.tone">
          <header class="card-h">
            <span class="pill">{{
              /查结/.test(b.title)
                ? '查结不建群'
                : /内结|不建群/.test(b.title)
                  ? '内结不建群'
                  : b.tone === 'warn'
                    ? '超时异常'
                    : b.tone === 'ok'
                      ? '办结'
                      : '进度同步'
            }}</span>
            <strong>{{ b.title.replace(/^协同进度同步[·\s]*/, '') || b.title }}</strong>
          </header>
          <dl class="kv">
            <div v-for="(r, ri) in b.rows" :key="ri" class="kv-row">
              <dt>{{ r.k }}</dt>
              <dd>{{ r.v }}</dd>
            </div>
          </dl>
          <p v-if="b.note" class="note">{{ b.note }}</p>
          <div v-if="b.actionHint || b.groupTitle || b.matterTitle" class="card-actions">
            <button
              v-if="b.groupTitle || b.matterTitle"
              type="button"
              class="act primary"
              @click="openMatterIm(b.groupTitle || b.matterTitle)"
            >
              {{ b.groupTitle ? `进入「${b.groupTitle}」` : '进入沟通' }}
            </button>
          </div>
        </article>

        <article v-else-if="b.type === 'story'" class="card story">
          <p v-if="b.lead" class="lead in-card">{{ b.lead }}</p>
          <section v-for="(sec, si) in b.sections" :key="si" class="story-sec">
            <h4>{{ sec.label }}</h4>
            <p v-if="sec.body">{{ sec.body }}</p>
            <ol v-if="sec.list?.length">
              <li v-for="(it, ii) in sec.list" :key="ii">{{ it }}</li>
            </ol>
          </section>
          <p v-if="b.status" class="status-line">状态 · {{ b.status }}</p>
          <p v-if="b.tip" class="tip">{{ b.tip }}</p>
        </article>

        <article v-else-if="b.type === 'task'" class="card task">
          <header class="card-h">
            <span class="pill me">待你确认</span>
            <strong>{{ b.title }}</strong>
          </header>
          <ul class="task-lines">
            <li v-for="(ln, li) in b.lines" :key="li">{{ ln }}</li>
          </ul>
        </article>

        <ul v-else-if="b.type === 'bullets'" class="plain-bullets">
          <li v-for="(it, ii) in b.items" :key="ii">{{ it }}</li>
        </ul>

        <p v-else-if="b.type === 'note'" class="note soft">{{ b.text }}</p>

        <p v-else-if="b.type === 'para'" class="para">{{ b.text }}</p>
      </template>
    </div>

    <template v-else>
      {{ message.text }}
    </template>

    <div v-if="liveCollab" class="collab">
      <div class="collab-h">{{ collabHeader }}</div>
      <p v-if="liveCollab.matterTitle" class="collab-work">
        锁事 · {{ liveCollab.matterTitle }}
      </p>
      <p v-if="collabPeople" class="collab-work">锁人 · {{ collabPeople }}</p>
      <div
        v-if="liveCollab.scene === 'challenge' || liveCollab.scene === 'trace'"
        class="collab-challenge"
      >
        <div v-if="liveCollab.sides?.length" class="sides">
          <p v-for="(side, si) in liveCollab.sides" :key="si">
            <b>{{ side.label }}</b>{{ side.claim }}
          </p>
        </div>
        <p v-if="liveCollab.scene === 'challenge'" class="ban">
          AI 禁区 · 不改抽检、不改入库账、不代写考核分数
        </p>
        <p v-else class="ban">AI 禁区 · 不改库存账、不定责</p>
        <p v-if="liveCollab.crossDomainWarn && liveCollab.scene === 'challenge'" class="ban">
          跨岗位 · 仓储发起，质检必须到场对质
        </p>
        <p v-else-if="liveCollab.crossDomainWarn && liveCollab.scene === 'trace'" class="ban">
          跨岗位 · 仓储发起，车间必须到场对账
        </p>
      </div>
      <p
        v-if="collabGroupTitle && liveCollab.actionMode === 'return'"
        class="collab-group"
      >
        协同群 · {{ collabGroupTitle }}
      </p>
      <p
        v-else-if="collabGroupTitle && liveCollab.actionMode !== 'return'"
        class="collab-work"
      >
        建议群名 · {{ collabGroupTitle }}
      </p>
      <p class="diag">{{ liveCollab.diagnosis }}</p>
      <p class="q">{{ liveCollab.question }}</p>
      <p v-if="liveCollab.originLocator" class="pin">
        {{ liveCollab.originLocator }}
      </p>
      <button
        type="button"
        class="collab-btn"
        @click="s.actOnCollabSuggest(liveCollab)"
      >
        {{ liveCollab.ctaLabel || '接受建议并建群' }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.bubble {
  max-width: min(640px, 92%);
  padding: 10px 14px;
  border-radius: 12px;
  font-size: 13.5px;
  line-height: 1.55;
  word-break: break-word;
}

.bubble.pc.user {
  background: #f4f4f4;
  color: #111;
  border-radius: 18px;
  white-space: pre-wrap;
}

.bubble.pc.assistant,
.bubble.pc.system {
  background: transparent;
  color: #111;
  border: none;
  padding: 2px 2px 4px;
  max-width: min(680px, 96%);
}

.bubble.pc.assistant.structured {
  padding: 0;
}

.bubble.ios {
  max-width: 78%;
  border-radius: 18px;
  font-size: 16px;
  line-height: 22px;
  letter-spacing: -0.41px;
  border: none;
}

.bubble.ios.user {
  background: #f4f4f4;
  color: #000;
  border-bottom-right-radius: 6px;
  white-space: pre-wrap;
}

.bubble.ios.assistant,
.bubble.ios.system {
  background: transparent;
  color: #000;
  border-bottom-left-radius: 6px;
  max-width: 94%;
  padding: 2px 0 4px;
}

.assist {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.lead,
.para {
  margin: 0;
  white-space: pre-wrap;
  color: #1c2430;
}

.lead.in-card {
  margin-bottom: 4px;
  font-size: 0.95em;
  color: #3a4652;
}

.card {
  border-radius: 14px;
  padding: 12px 14px;
  background: #f6f8fa;
  border: 1px solid rgba(0, 0, 0, 0.05);
}

.card.sync {
  background: linear-gradient(180deg, #f3faf7 0%, #f7f9fb 100%);
  border-color: rgba(45, 154, 127, 0.22);
}

.card.sync.warn {
  background: linear-gradient(180deg, #fff8f2 0%, #faf7f4 100%);
  border-color: rgba(196, 92, 38, 0.28);
}

.card.sync.ok {
  background: linear-gradient(180deg, #f3faf4 0%, #f7faf8 100%);
  border-color: rgba(103, 194, 58, 0.28);
}

.card.story {
  background: #f7f8fa;
}

.card.task {
  background: linear-gradient(180deg, #fff9f3 0%, #faf8f5 100%);
  border-color: rgba(196, 92, 38, 0.22);
}

.card-h {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.card-h strong {
  font-size: 14px;
  font-weight: 650;
  color: #111;
  line-height: 1.35;
}

.bubble.ios .card-h strong {
  font-size: 16px;
}

.pill {
  flex: none;
  font-size: 11px;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 999px;
  background: rgba(45, 154, 127, 0.14);
  color: #1a6b56;
}

.sync.warn .pill {
  background: rgba(196, 92, 38, 0.14);
  color: #a0481c;
}

.sync.ok .pill {
  background: rgba(103, 194, 58, 0.16);
  color: #3d8b28;
}

.pill.me {
  background: rgba(196, 92, 38, 0.14);
  color: #a0481c;
}

.kv {
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.kv-row {
  display: grid;
  grid-template-columns: 52px 1fr;
  gap: 8px;
  align-items: start;
}

.kv-row dt {
  margin: 0;
  font-size: 12px;
  font-weight: 650;
  color: #7a8691;
  padding-top: 1px;
}

.kv-row dd {
  margin: 0;
  font-size: 13.5px;
  color: #1c2430;
  line-height: 1.45;
}

.bubble.ios .kv-row dd {
  font-size: 15px;
}

.story-sec {
  padding: 8px 0;
  border-top: 0.5px solid rgba(0, 0, 0, 0.06);
}

.story-sec:first-of-type {
  border-top: none;
  padding-top: 0;
}

.story-sec h4 {
  margin: 0 0 4px;
  font-size: 12px;
  font-weight: 700;
  color: #5a6670;
  letter-spacing: 0.02em;
}

.story-sec p {
  margin: 0;
  font-size: 13.5px;
  color: #1c2430;
  white-space: pre-wrap;
}

.story-sec ol {
  margin: 4px 0 0;
  padding-left: 1.2em;
  color: #1c2430;
  font-size: 13.5px;
}

.story-sec li + li {
  margin-top: 4px;
}

.status-line {
  margin: 10px 0 0;
  padding-top: 10px;
  border-top: 0.5px solid rgba(0, 0, 0, 0.06);
  font-size: 12.5px;
  font-weight: 650;
  color: #2a6fa0;
}

.tip {
  margin: 8px 0 0;
  font-size: 12.5px;
  color: #6a757e;
  white-space: pre-wrap;
  line-height: 1.5;
}

.task-lines {
  margin: 0;
  padding: 0;
  list-style: none;
}

.task-lines li {
  position: relative;
  padding-left: 12px;
  font-size: 13.5px;
  color: #2f3a44;
  line-height: 1.5;
}

.task-lines li + li {
  margin-top: 6px;
}

.task-lines li::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0.55em;
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #c45c26;
}

.plain-bullets {
  margin: 0;
  padding-left: 1.15em;
  color: #1c2430;
}

.plain-bullets li + li {
  margin-top: 4px;
}

.note {
  margin: 10px 0 0;
  font-size: 12px;
  color: #7a8691;
  line-height: 1.45;
}

.note.soft {
  margin: 0;
  padding: 8px 10px;
  border-radius: 10px;
  background: #f3f5f7;
  color: #6a757e;
}

.card-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.act {
  border: none;
  border-radius: 10px;
  padding: 8px 12px;
  font-size: 13px;
  font-weight: 650;
  cursor: pointer;
}

.act.primary {
  background: #2d9a7f;
  color: #fff;
}

.act.ghost {
  background: rgba(0, 0, 0, 0.05);
  color: #3a4652;
}

.voice-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.mic {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.08);
  color: #333;
  font-size: 11px;
  font-weight: 700;
  line-height: 1;
}

.bubble.pc.assistant .mic,
.bubble.ios.assistant .mic {
  background: rgba(16, 163, 127, 0.14);
  color: #0d8a6a;
}

.wave {
  display: inline-flex;
  align-items: flex-end;
  gap: 2px;
  height: 16px;
}

.wave i {
  display: block;
  width: 3px;
  border-radius: 2px;
  background: currentColor;
  opacity: 0.85;
  animation: pulse 1s ease-in-out infinite;
}

.wave i:nth-child(1) {
  height: 6px;
  animation-delay: 0s;
}
.wave i:nth-child(2) {
  height: 12px;
  animation-delay: 0.1s;
}
.wave i:nth-child(3) {
  height: 16px;
  animation-delay: 0.2s;
}
.wave i:nth-child(4) {
  height: 10px;
  animation-delay: 0.3s;
}
.wave i:nth-child(5) {
  height: 7px;
  animation-delay: 0.4s;
}

@keyframes pulse {
  0%,
  100% {
    transform: scaleY(0.7);
    opacity: 0.55;
  }
  50% {
    transform: scaleY(1);
    opacity: 1;
  }
}

.sec {
  font-size: 12px;
  font-weight: 650;
  opacity: 0.9;
}

.transcript {
  margin: 0;
  opacity: 0.95;
  font-size: 0.95em;
  white-space: pre-wrap;
}

.img-wrap {
  position: relative;
  margin: -2px -2px 8px;
  border-radius: 10px;
  overflow: hidden;
  background: rgba(0, 0, 0, 0.06);
}

.bubble.ios .img-wrap {
  border-radius: 14px;
  margin: -4px -4px 8px;
}

.img-wrap img {
  display: block;
  width: 100%;
  max-width: 280px;
  height: auto;
  vertical-align: top;
}

.src-tag {
  position: absolute;
  top: 8px;
  left: 8px;
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(0, 0, 0, 0.55);
  color: #fff;
  font-size: 11px;
  font-weight: 600;
}

.bubble.pc.user.voice,
.bubble.ios.user.voice {
  background: #f4f4f4;
  color: #111;
}

.bubble.pc.user.image,
.bubble.ios.user.image {
  background: #f4f4f4;
  color: #111;
  padding: 8px;
}

.caption {
  margin: 0;
  font-size: 0.92em;
  opacity: 0.92;
  white-space: pre-wrap;
}

.collab {
  margin-top: 10px;
  padding: 10px 12px;
  border-radius: 12px;
  background: #eef7f4;
  border: 1px solid rgba(45, 154, 127, 0.28);
}

.collab-h {
  font-size: 12px;
  font-weight: 700;
  color: #1a5c4c;
  margin-bottom: 6px;
}

.collab-group {
  margin: 0 0 4px;
  font-size: 13.5px;
  font-weight: 700;
  color: #1a2228;
  line-height: 1.35;
}

.collab-work {
  margin: 0 0 8px;
  font-size: 12px;
  color: #5a6670;
}

.collab-challenge {
  margin: 0 0 10px;
  padding: 8px 10px;
  border-radius: 8px;
  background: #f4f1e8;
  border: 1px solid #e4d9b3;
}
.collab-challenge .sides p {
  margin: 0 0 4px;
  font-size: 12.5px;
  color: #3a3428;
}
.collab-challenge .ban {
  margin: 6px 0 0;
  font-size: 12px;
  color: #8a4b12;
  font-weight: 650;
}

.diag,
.q {
  margin: 0 0 6px;
  font-size: 12.5px;
  line-height: 1.45;
  color: #2f3d48;
  white-space: pre-wrap;
}

.q {
  color: #1a5c4c;
  font-weight: 600;
}

.pin {
  margin: 0 0 8px;
  font-size: 11px;
  line-height: 1.4;
  color: #5a6a76;
  word-break: break-all;
}

.collab-btn {
  margin-top: 4px;
  padding: 8px 12px;
  border-radius: 8px;
  border: none;
  background: #2d9a7f;
  color: #fff;
  font-size: 12.5px;
  font-weight: 650;
  cursor: pointer;
}

.bubble.ios .collab-btn {
  font-size: 15px;
  border-radius: 10px;
  padding: 10px 14px;
}
</style>
