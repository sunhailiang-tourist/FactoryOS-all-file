<script setup lang="ts">
/**
 * PC · 群资料 — 改名(普通群) · 拉人踢人 · 昵称 · 退群/解散
 */
import { computed, ref, watch } from 'vue'
import { imStore as im } from '../../mock/im'

const titleDraft = ref('')
const nickDraft = ref('')
const editingId = ref<string | null>(null)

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

function startEdit(contactId: string, current?: string) {
  editingId.value = contactId
  nickDraft.value = current ?? ''
}

function saveNick() {
  if (!editingId.value) return
  im.setNickname(editingId.value, nickDraft.value)
  editingId.value = null
}

function saveTitle() {
  im.renameGroup(titleDraft.value)
}
</script>

<template>
  <aside class="panel">
    <header>
      <strong>群资料</strong>
      <button type="button" class="x" @click="im.groupPanelOpen.value = false">×</button>
    </header>

    <div class="block">
      <label>群名称</label>
      <div class="title-row">
        <input
          v-model="titleDraft"
          :disabled="!canRename"
          maxlength="30"
          :placeholder="aiPush ? 'AI 推动群名称锁定' : '自定义群名'"
        />
        <button v-if="canRename" type="button" class="sm" @click="saveTitle">保存</button>
      </div>
      <p v-if="aiPush" class="tip">AI 推动群名称由事项锁定，可自由拉人踢人</p>
    </div>

    <div class="block">
      <div class="block-h">
        <span>成员 {{ conv?.memberIds.length ?? 0 }}</span>
        <button type="button" class="link" @click="im.openContacts('add_members')">
          + 添加
        </button>
      </div>
      <ul>
        <li v-for="m in conv?.members ?? []" :key="m.contactId">
          <div>
            <strong>{{ im.contactById(m.contactId)?.name }}</strong>
            <small
              >{{ m.role === 'owner' ? '群主' : m.role }} ·
              {{ im.contactById(m.contactId)?.dept }}</small
            >
            <em v-if="m.nickname">昵称：{{ m.nickname }}</em>
          </div>
          <div class="ops">
            <button type="button" class="link" @click="startEdit(m.contactId, m.nickname)">
              昵称
            </button>
            <button
              v-if="m.contactId !== im.meId.value"
              type="button"
              class="link danger"
              @click="im.removeMember(m.contactId)"
            >
              移出
            </button>
          </div>
        </li>
      </ul>
    </div>

    <div v-if="editingId" class="edit">
      <input v-model="nickDraft" placeholder="群内昵称" maxlength="20" />
      <button type="button" @click="saveNick">保存昵称</button>
    </div>

    <div class="danger">
      <button type="button" @click="im.leaveGroup()">退群</button>
      <button
        v-if="!aiPush"
        type="button"
        class="bad"
        @click="im.dissolveGroup()"
      >
        解散群
      </button>
    </div>
  </aside>
</template>

<style scoped>
.panel {
  width: 260px;
  flex: none;
  border-left: 1px solid rgba(55, 75, 80, 0.1);
  background: #fbfcfc;
  display: flex;
  flex-direction: column;
  padding: 12px;
  gap: 12px;
  overflow: auto;
}
header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.x {
  border: none;
  background: transparent;
  font-size: 18px;
  cursor: pointer;
  color: #5a6670;
}
.block label,
.block-h {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  color: #5a6670;
  margin-bottom: 6px;
}
.title-row {
  display: flex;
  gap: 6px;
}
.title-row input,
.edit input {
  flex: 1;
  padding: 7px 9px;
  border-radius: 8px;
  border: 1px solid rgba(55, 75, 80, 0.16);
  font-size: 13px;
}
.title-row input:disabled {
  background: #eef1f0;
  color: #6a757e;
}
.sm,
.edit button {
  padding: 6px 10px;
  border-radius: 7px;
  border: none;
  background: #2d9a7f;
  color: #fff;
  font-size: 12px;
  cursor: pointer;
}
.tip {
  margin: 6px 0 0;
  font-size: 11px;
  color: #8a949c;
}
ul {
  list-style: none;
  margin: 0;
  padding: 0;
}
li {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 0;
  border-bottom: 1px solid rgba(55, 75, 80, 0.06);
}
li strong {
  display: block;
  font-size: 13px;
  color: #1a2228;
}
li small,
li em {
  display: block;
  font-size: 11px;
  color: #6a757e;
  font-style: normal;
}
.ops {
  display: flex;
  flex-direction: column;
  gap: 2px;
  align-items: flex-end;
}
.link {
  border: none;
  background: transparent;
  color: #2a6fa0;
  font-size: 11px;
  cursor: pointer;
}
.link.danger {
  color: #c45c26;
}
.edit {
  display: flex;
  gap: 6px;
}
.danger {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: auto;
}
.danger button {
  padding: 9px;
  border-radius: 8px;
  border: 1px solid rgba(55, 75, 80, 0.16);
  background: #fff;
  cursor: pointer;
  font-size: 13px;
}
.danger .bad {
  color: #a03a1a;
  border-color: rgba(196, 92, 38, 0.35);
}
</style>
