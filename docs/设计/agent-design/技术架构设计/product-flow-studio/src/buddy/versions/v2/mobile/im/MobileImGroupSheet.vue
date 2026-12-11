<script setup lang="ts">
/**
 * 手机 · 群资料 sheet（··· 入口）
 */
import { computed, ref, watch } from 'vue'
import { imStore as im } from '../../mock/im'

const titleDraft = ref('')
const conv = computed(() => im.activeConv.value)
const aiPush = computed(() => im.isAiPush(conv.value))
const canRename = computed(() => conv.value?.kind === 'group' && !aiPush.value)

watch(
  () => conv.value?.title,
  (t) => {
    titleDraft.value = t ?? ''
  },
  { immediate: true },
)

function close() {
  im.groupPanelOpen.value = false
}
</script>

<template>
  <div class="mask" @click.self="close">
    <div class="sheet">
      <header>
        <strong>群资料</strong>
        <button type="button" @click="close">完成</button>
      </header>

      <div class="card">
        <label>群名称</label>
        <input
          v-model="titleDraft"
          :disabled="!canRename"
          maxlength="30"
        />
        <button v-if="canRename" type="button" class="save" @click="im.renameGroup(titleDraft)">
          保存群名
        </button>
        <p v-else class="tip">AI 推动群名称锁定 · 仍可拉人踢人</p>
      </div>

      <div class="card">
        <div class="row-h">
          <span>群成员 ({{ conv?.memberIds.length }})</span>
          <button type="button" @click="im.openContacts('add_members')">添加</button>
        </div>
        <button
          v-for="m in conv?.members ?? []"
          :key="m.contactId"
          type="button"
          class="member"
        >
          <span class="av">{{ (im.contactById(m.contactId)?.name ?? '?').slice(0, 1) }}</span>
          <span class="meta">
            <strong>{{ im.contactById(m.contactId)?.name }}</strong>
            <small>{{ m.role === 'owner' ? '群主/主持' : m.nickname || '成员' }}</small>
          </span>
          <button
            v-if="m.contactId !== im.meId.value"
            type="button"
            class="kick"
            @click.stop="im.removeMember(m.contactId)"
          >
            移出
          </button>
        </button>
      </div>

      <button type="button" class="leave" @click="im.leaveGroup()">删除并退出</button>
      <button
        v-if="!aiPush"
        type="button"
        class="dissolve"
        @click="im.dissolveGroup()"
      >
        解散群聊
      </button>
    </div>
  </div>
</template>

<style scoped>
.mask {
  position: absolute;
  inset: 0;
  z-index: 52;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: flex-end;
}
.sheet {
  width: 100%;
  max-height: 85%;
  overflow: auto;
  background: #ededed;
  border-radius: 12px 12px 0 0;
  padding-bottom: 24px;
}
header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 16px;
  background: #f7f7f7;
  position: sticky;
  top: 0;
}
header strong {
  font-size: 16px;
}
header button {
  border: none;
  background: transparent;
  color: #576b95;
  font-size: 16px;
}
.card {
  margin: 10px 12px;
  padding: 12px;
  border-radius: 10px;
  background: #fff;
}
.card label {
  display: block;
  font-size: 12px;
  color: #888;
  margin-bottom: 6px;
}
.card input {
  width: 100%;
  box-sizing: border-box;
  padding: 10px;
  border: none;
  border-radius: 6px;
  background: #f2f2f7;
  font-size: 15px;
}
.card input:disabled {
  color: #888;
}
.save {
  margin-top: 8px;
  border: none;
  background: transparent;
  color: #07c160;
  font-size: 14px;
  font-weight: 600;
}
.tip {
  margin: 8px 0 0;
  font-size: 12px;
  color: #888;
}
.row-h {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 13px;
  color: #666;
}
.row-h button {
  border: none;
  background: transparent;
  color: #576b95;
  font-size: 14px;
}
.member {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 10px 0;
  border: none;
  border-top: 0.5px solid rgba(0, 0, 0, 0.06);
  background: transparent;
  text-align: left;
}
.av {
  width: 36px;
  height: 36px;
  border-radius: 4px;
  background: #2d9a7f;
  color: #fff;
  display: grid;
  place-items: center;
  font-weight: 700;
}
.meta {
  flex: 1;
}
.meta strong {
  display: block;
  font-size: 15px;
  color: #111;
}
.meta small {
  font-size: 12px;
  color: #888;
}
.kick {
  border: none;
  background: transparent;
  color: #c45c26;
  font-size: 13px;
}
.leave,
.dissolve {
  display: block;
  width: calc(100% - 24px);
  margin: 8px 12px 0;
  padding: 14px;
  border: none;
  border-radius: 10px;
  background: #fff;
  color: #fa5151;
  font-size: 16px;
}
</style>
