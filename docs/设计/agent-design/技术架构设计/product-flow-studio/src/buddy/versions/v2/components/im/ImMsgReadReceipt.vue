<script setup lang="ts">
/**
 * 钉钉式已读回执 — 群：谁已读/谁未读；单聊：已读/未读
 */
import { computed, ref } from 'vue'
import { imStore as im } from '../../mock/im'
import type { ImConversation, ImMessage } from '../../mock/im/types'

const props = defineProps<{
  conv: ImConversation
  msg: ImMessage
}>()

const open = ref(false)

const split = computed(() => im.readReceiptSplit(props.conv, props.msg))

const label = computed(() => {
  if (props.conv.kind === 'dm') {
    return split.value.unreadIds.length ? '未读' : '已读'
  }
  const r = split.value.readIds.length
  const u = split.value.unreadIds.length
  if (!u) return `全部已读 · ${r}人`
  if (!r) return `未读 · ${u}人`
  return `已读 ${r} · 未读 ${u}`
})

function toggle() {
  open.value = !open.value
}
</script>

<template>
  <div class="rr" :class="{ me: msg.fromId === im.meId.value }">
    <button type="button" class="rr-btn" :class="{ unread: split.unreadIds.length }" @click.stop="toggle">
      {{ label }}
    </button>
    <div v-if="open" class="rr-panel" @click.stop>
      <div class="col">
        <h5>已读 {{ split.readNames.length }}</h5>
        <p v-if="!split.readNames.length" class="empty">暂无</p>
        <ul v-else>
          <li v-for="n in split.readNames" :key="'r' + n">{{ n }}</li>
        </ul>
      </div>
      <div class="col">
        <h5>未读 {{ split.unreadNames.length }}</h5>
        <p v-if="!split.unreadNames.length" class="empty">暂无</p>
        <ul v-else>
          <li v-for="n in split.unreadNames" :key="'u' + n">{{ n }}</li>
        </ul>
      </div>
      <button type="button" class="close" @click="open = false">收起</button>
    </div>
  </div>
</template>

<style scoped>
.rr {
  position: relative;
  margin-top: 4px;
  display: flex;
  justify-content: flex-start;
}

.rr.me {
  justify-content: flex-end;
}

.rr-btn {
  border: none;
  background: transparent;
  padding: 0;
  font-size: 11px;
  color: #8a969e;
  cursor: pointer;
}

.rr-btn.unread {
  color: #c45c26;
}

.rr-btn:hover {
  color: #2d9a7f;
}

.rr-panel {
  position: absolute;
  top: 100%;
  right: 0;
  z-index: 6;
  margin-top: 4px;
  min-width: 200px;
  max-width: 260px;
  padding: 10px;
  border-radius: 10px;
  background: #fff;
  box-shadow: 0 10px 28px rgba(20, 40, 50, 0.18);
  border: 1px solid rgba(55, 75, 80, 0.1);
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.rr:not(.me) .rr-panel {
  right: auto;
  left: 0;
}

.col h5 {
  margin: 0 0 4px;
  font-size: 11px;
  color: #5a6670;
}

.col ul {
  margin: 0;
  padding: 0;
  list-style: none;
  max-height: 120px;
  overflow: auto;
}

.col li {
  font-size: 12px;
  color: #1a2228;
  padding: 2px 0;
}

.empty {
  margin: 0;
  font-size: 11px;
  color: #a0a8b0;
}

.close {
  grid-column: 1 / -1;
  margin-top: 4px;
  border: none;
  background: #f3f5f6;
  border-radius: 6px;
  padding: 6px;
  font-size: 12px;
  color: #576b95;
  cursor: pointer;
}
</style>
