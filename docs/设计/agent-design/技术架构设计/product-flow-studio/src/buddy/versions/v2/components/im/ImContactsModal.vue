<script setup lang="ts">
/**
 * PC · 组织通讯录 — 搜索 / 点人单聊 / 多选建群或加成员
 */
import { computed } from 'vue'
import { imStore as im } from '../../mock/im'

const title = computed(() => {
  if (im.contactsMode.value === 'create_group') return '发起群聊'
  if (im.contactsMode.value === 'add_members') return '添加成员'
  return '组织通讯录'
})

const multi = computed(() => im.contactsMode.value !== 'dm')

function onRow(id: string) {
  if (multi.value) im.toggleContactPick(id)
  else im.startDmWith(id)
}
</script>

<template>
  <div class="mask" @click.self="im.closeContacts()">
    <div class="card">
      <header>
        <strong>{{ title }}</strong>
        <button type="button" @click="im.closeContacts()">×</button>
      </header>
      <input
        v-model="im.contactSearch.value"
        class="search"
        placeholder="搜索姓名 / 部门 / 职位"
      />
      <div class="body">
        <section v-for="g in im.orgDirectory.value" :key="g.dept">
          <h4>{{ g.dept }} · {{ g.people.length }}人</h4>
          <button
            v-for="p in g.people"
            :key="p.id"
            type="button"
            class="row"
            :class="{ on: im.contactPickIds.value.includes(p.id) }"
            @click="onRow(p.id)"
          >
            <span class="av">{{ p.name.slice(0, 1) }}</span>
            <span class="meta">
              <strong>{{ p.name }}</strong>
              <small>{{ p.title }}</small>
            </span>
            <em v-if="multi" class="chk" :class="{ on: im.contactPickIds.value.includes(p.id) }" />
          </button>
        </section>
        <p v-if="!im.orgDirectory.value.length" class="empty">无匹配人员</p>
      </div>
      <footer v-if="multi">
        <span>已选 {{ im.contactPickIds.value.length }} 人</span>
        <button type="button" class="primary" @click="im.confirmContactsAction()">
          {{ im.contactsMode.value === 'add_members' ? '添加' : '创建群聊' }}
        </button>
      </footer>
    </div>
  </div>
</template>

<style scoped>
.mask {
  position: absolute;
  inset: 0;
  z-index: 20;
  background: rgba(20, 28, 32, 0.35);
  display: grid;
  place-items: center;
}
.card {
  width: min(420px, 92%);
  max-height: 78%;
  display: flex;
  flex-direction: column;
  background: #fff;
  border-radius: 14px;
  overflow: hidden;
  box-shadow: 0 20px 48px rgba(20, 40, 50, 0.22);
}
header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 14px;
  border-bottom: 1px solid rgba(55, 75, 80, 0.1);
}
header button {
  border: none;
  background: transparent;
  font-size: 20px;
  cursor: pointer;
  color: #5a6670;
}
.search {
  margin: 10px 12px 0;
  padding: 9px 12px;
  border-radius: 10px;
  border: 1px solid rgba(55, 75, 80, 0.16);
  font-size: 13px;
}
.body {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 8px 0 12px;
}
h4 {
  margin: 10px 14px 4px;
  font-size: 11px;
  color: #8a949c;
  font-weight: 600;
}
.row {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 10px 14px;
  border: none;
  background: transparent;
  text-align: left;
  cursor: pointer;
}
.row:hover,
.row.on {
  background: rgba(45, 154, 127, 0.1);
}
.av {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  background: #2d9a7f;
  color: #fff;
  display: grid;
  place-items: center;
  font-weight: 700;
  font-size: 14px;
  flex: none;
}
.meta {
  flex: 1;
  min-width: 0;
}
.meta strong {
  display: block;
  font-size: 14px;
  color: #1a2228;
}
.meta small {
  font-size: 11px;
  color: #6a757e;
}
.chk {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 1.5px solid #c6c6c6;
  flex: none;
}
.chk.on {
  background: #07c160;
  border-color: #07c160;
}
.empty {
  text-align: center;
  color: #8a949c;
  font-size: 13px;
  padding: 24px;
}
footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  border-top: 1px solid rgba(55, 75, 80, 0.1);
  font-size: 13px;
  color: #5a6670;
}
.primary {
  padding: 8px 16px;
  border: none;
  border-radius: 8px;
  background: #2d9a7f;
  color: #fff;
  font-weight: 650;
  cursor: pointer;
}
</style>
