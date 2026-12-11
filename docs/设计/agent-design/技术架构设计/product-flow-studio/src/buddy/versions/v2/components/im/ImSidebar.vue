<script setup lang="ts">
/**
 * PC · IM 会话列表 — 三分标签：AI推动 / 普通群 / 单聊 + 进度角标
 */
import { imStore as im } from '../../mock/im'
import { useImLive } from '../../mock/im/use-im-live'
import type { ImConversation } from '../../mock/im/types'

const { visibleConversations } = useImLive()

function preview(c: ImConversation) {
  const last = c.messages[c.messages.length - 1]
  if (last) {
    if (last.kind === 'file') return `[文件] ${last.fileName ?? last.text}`
    if (last.kind === 'image') return `[图片] ${last.text}`
    if (last.kind === 'task_card') return `[任务卡] ${last.matterTitle ?? last.text}`
    if (last.kind === 'andon_card')
      return `[异常卡] ${last.andon?.line ?? last.matterTitle ?? last.text}`
    if (last.kind === 'voice_call_summary')
      return `[语音摘要] ${last.callSummary?.peerName ?? last.text}`
    if (last.kind === 'chat_record')
      return `[聊天记录] ${last.recordCount || last.recordItems?.length || 0} 条`
    if (last.kind === 'system' || last.kind === 'ai_open')
      return last.text.replace(/\n/g, ' ').slice(0, 36)
    return last.text.replace(/\n/g, ' ').slice(0, 36)
  }
  return c.previewHint || '暂无消息'
}

function timeLabel(ts: number) {
  const d = new Date(ts)
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}
</script>

<template>
  <aside class="im-side">
    <header class="head">
      <div class="head-l">
        <strong>沟通</strong>
        <span>AI推动 / 普通群 / 单聊</span>
      </div>
      <div class="head-acts">
        <button type="button" @click="im.openContacts('create_group')">建群</button>
        <button type="button" class="primary" @click="im.openContacts('dm')">通讯录</button>
        <em v-if="im.unreadTotal.value" class="head-unread">{{ im.unreadTotal.value }}</em>
      </div>
    </header>
    <div class="list">
      <button
        v-for="c in visibleConversations"
        :key="c.id"
        type="button"
        class="row"
        :class="{
          on: c.id === im.activeConvId.value,
          'mention-glow': im.hasMentionAlert(c),
        }"
        @click="im.selectConv(c.id)"
      >
        <div class="top">
          <strong>
            <i
              class="tag"
              :class="{
                ai: im.isAiPush(c),
                ng: c.category === 'normal_group',
                dm: c.category === 'dm' || (!im.isAiPush(c) && c.kind === 'dm'),
              }"
              >{{ im.categoryTag(c) }}</i
            >
            <i
              v-if="im.progressTag(c)"
              class="prog"
              :class="{
                abn:
                  c.lifecycle === 'timeout_abnormal' || im.progressTag(c) === '超时异常',
                wait: im.progressTag(c) === '待认领',
              }"
              >{{ im.progressTag(c) }}</i
            >
            <i v-if="im.hasMentionAlert(c)" class="at-me">有人@我</i>
            {{ c.title }}
          </strong>
          <time>{{ timeLabel(c.updatedAt) }}</time>
        </div>
        <p>{{ preview(c) }}</p>
        <em v-if="c.unread" class="badge">{{ c.unread > 9 ? '9+' : c.unread }}</em>
      </button>
      <p v-if="!visibleConversations.length" class="empty">暂无会话</p>
    </div>
  </aside>
</template>

<style scoped>
.im-side {
  width: 280px;
  flex: none;
  display: flex;
  flex-direction: column;
  border-right: 1px solid rgba(55, 75, 80, 0.1);
  background: #f7f9f8;
  min-height: 0;
}

.head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
  padding: 14px 12px 10px;
}

.head-l {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.head strong {
  font-size: 15px;
}

.head span {
  font-size: 11px;
  color: #7a868f;
}

.head-acts {
  display: flex;
  gap: 4px;
  flex: none;
}

.head-acts button {
  border: none;
  background: transparent;
  color: #576b95;
  font-size: 12px;
  padding: 4px 6px;
  border-radius: 6px;
  cursor: pointer;
}

.head-acts button.primary {
  color: #1a7f5a;
  font-weight: 650;
  background: rgba(45, 154, 127, 0.1);
}

.head-acts button:hover {
  background: rgba(45, 154, 127, 0.14);
}

.head-unread {
  min-width: 16px;
  height: 16px;
  padding: 0 4px;
  border-radius: 8px;
  background: #fa5151;
  color: #fff;
  font-size: 10px;
  font-style: normal;
  font-weight: 700;
  display: inline-grid;
  place-items: center;
  line-height: 1;
}

.list {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 4px 8px 12px;
}

.row {
  position: relative;
  display: block;
  width: 100%;
  text-align: left;
  padding: 10px 12px;
  margin-bottom: 4px;
  border-radius: 10px;
  border: none;
  background: transparent;
  cursor: pointer;
}

.row:hover,
.row.on {
  background: rgba(45, 154, 127, 0.12);
}

/** AI 推动群被 @：隐隐闪红，直到打开阅读 */
.row.mention-glow {
  animation: mention-pulse 1.6s ease-in-out infinite;
  background: rgba(250, 81, 81, 0.06);
  box-shadow: inset 0 0 0 1px rgba(250, 81, 81, 0.28);
}

@keyframes mention-pulse {
  0%,
  100% {
    box-shadow:
      inset 0 0 0 1px rgba(250, 81, 81, 0.22),
      0 0 0 0 rgba(250, 81, 81, 0);
  }
  50% {
    box-shadow:
      inset 0 0 0 1px rgba(250, 81, 81, 0.55),
      0 0 10px 1px rgba(250, 81, 81, 0.22);
  }
}

.at-me {
  font-style: normal;
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 4px;
  background: rgba(250, 81, 81, 0.14);
  color: #d93838;
  font-weight: 700;
  flex: none;
}

.top {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 4px;
}

.top strong {
  font-size: 13px;
  color: #1a2228;
  display: flex;
  align-items: center;
  gap: 4px;
  min-width: 0;
  flex-wrap: wrap;
}

.tag {
  font-style: normal;
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 4px;
  background: #8a949c;
  color: #fff;
  font-weight: 600;
  flex: none;
}

.tag.ai {
  background: #2a6fa0;
}

.tag.ng {
  background: #2d9a7f;
}

.tag.dm {
  background: #6a757e;
}

.prog {
  font-style: normal;
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 4px;
  background: #e8f4ef;
  color: #1a5c4c;
  font-weight: 600;
  flex: none;
}

.prog.abn {
  background: #fde8e4;
  color: #a03a1a;
}

.prog.wait {
  background: #fff3e6;
  color: #c45c26;
}

time {
  font-size: 10px;
  color: #8a949c;
  flex: none;
}

.row p {
  margin: 0;
  font-size: 12px;
  color: #5a6670;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.badge {
  position: absolute;
  right: 10px;
  bottom: 10px;
  min-width: 16px;
  height: 16px;
  padding: 0 4px;
  border-radius: 8px;
  background: #e25555;
  color: #fff;
  font-size: 10px;
  font-style: normal;
  line-height: 16px;
  text-align: center;
}

.empty {
  margin: 24px 12px;
  text-align: center;
  font-size: 12px;
  color: #8a949c;
}
</style>
