<script setup lang="ts">
/**
 * 手机 · IM 列表 — 三分标签与 PC 一致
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
      return `[异常卡] ${last.andon?.line ?? last.text}`
    if (last.kind === 'chat_record')
      return `[聊天记录] ${last.recordCount || last.recordItems?.length || 0} 条`
    return last.text.replace(/\n/g, ' ').slice(0, 28)
  }
  return c.previewHint || '暂无消息'
}

function avatarText(c: ImConversation) {
  if (im.isAiPush(c)) return 'AI'
  if (c.kind === 'group') return '群'
  return c.title.slice(0, 1)
}
</script>

<template>
  <div class="m-list">
    <header class="nav">
      <h1>沟通</h1>
      <div class="nav-acts">
        <button type="button" @click="im.openContacts('create_group')">建群</button>
        <button type="button" class="primary" @click="im.openContacts('dm')">通讯录</button>
        <span v-if="im.unreadTotal.value" class="badge">{{ im.unreadTotal.value }}</span>
      </div>
    </header>
    <button
      v-for="c in visibleConversations"
      :key="c.id"
      type="button"
      class="row"
      :class="{ 'mention-glow': im.hasMentionAlert(c) }"
      @click="im.selectConv(c.id)"
    >
      <div class="avatar" :class="{ ai: im.isAiPush(c), glow: im.hasMentionAlert(c) }">
        {{ avatarText(c) }}
      </div>
      <div class="body">
        <strong>
          <i
            class="tag"
            :class="{
              ai: im.isAiPush(c),
              ng: c.category === 'normal_group',
              dm: c.category === 'dm',
            }"
            >{{ im.categoryTag(c) }}</i
          >
          <i
            v-if="im.progressTag(c)"
            class="prog"
            :class="{
              abn: c.lifecycle === 'timeout_abnormal' || im.progressTag(c) === '超时异常',
              wait: im.progressTag(c) === '待认领',
            }"
            >{{ im.progressTag(c) }}</i
          >
          <i v-if="im.hasMentionAlert(c)" class="at-me">有人@我</i>
          {{ c.title }}
        </strong>
        <p>{{ preview(c) }}</p>
      </div>
      <em v-if="c.unread">{{ c.unread }}</em>
    </button>
    <p v-if="!visibleConversations.length" class="empty">暂无会话</p>
  </div>
</template>

<style scoped>
.m-list {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--ios-fill, #f2f2f7);
}

.nav {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px 8px;
  background: rgba(255, 255, 255, 0.86);
  backdrop-filter: blur(12px);
  border-bottom: 0.5px solid var(--ios-separator, rgba(60, 60, 67, 0.12));
}

.nav h1 {
  margin: 0;
  font-size: var(--ios-title3, 20px);
  font-weight: 700;
}

.nav-acts {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 8px;
}

.nav-acts button {
  border: none;
  background: transparent;
  color: #576b95;
  font-size: 15px;
  padding: 4px 2px;
}

.nav-acts button.primary {
  color: #07c160;
  font-weight: 650;
}

.badge {
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 9px;
  background: #ff3b30;
  color: #fff;
  font-size: 11px;
  line-height: 18px;
  text-align: center;
}

.row {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 12px 16px;
  border: none;
  border-bottom: 0.5px solid rgba(60, 60, 67, 0.12);
  background: #fff;
  text-align: left;
}

.row.mention-glow {
  animation: mention-pulse 1.6s ease-in-out infinite;
  background: rgba(255, 59, 48, 0.06);
}

@keyframes mention-pulse {
  0%,
  100% {
    box-shadow: inset 3px 0 0 rgba(255, 59, 48, 0.35);
  }
  50% {
    box-shadow:
      inset 3px 0 0 rgba(255, 59, 48, 0.85),
      0 0 12px rgba(255, 59, 48, 0.18);
  }
}

.avatar {
  width: 44px;
  height: 44px;
  border-radius: 6px;
  background: #2d9a7f;
  color: #fff;
  font-size: 14px;
  font-weight: 700;
  display: grid;
  place-items: center;
  flex: none;
}

.avatar.ai {
  background: #2a6fa0;
}

.avatar.glow {
  box-shadow: 0 0 0 2px rgba(255, 59, 48, 0.55);
}

.at-me {
  font-style: normal;
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 3px;
  background: rgba(255, 59, 48, 0.14);
  color: #d93838;
  font-weight: 700;
}

.body {
  flex: 1;
  min-width: 0;
}

.body strong {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px;
  font-size: 16px;
  font-weight: 600;
  color: #111;
}

.tag {
  font-style: normal;
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 3px;
  background: #8a949c;
  color: #fff;
  font-weight: 600;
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
  border-radius: 3px;
  background: #e8f4ef;
  color: #1a5c4c;
  font-weight: 600;
}

.prog.abn {
  background: #fde8e4;
  color: #a03a1a;
}

.prog.wait {
  background: #fff3e6;
  color: #c45c26;
}

.body p {
  margin: 4px 0 0;
  font-size: 13px;
  color: #888;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.row em {
  font-style: normal;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 9px;
  background: #ff3b30;
  color: #fff;
  font-size: 11px;
  line-height: 18px;
  text-align: center;
  flex: none;
}

.empty {
  margin: 40px;
  text-align: center;
  color: #888;
}
</style>
