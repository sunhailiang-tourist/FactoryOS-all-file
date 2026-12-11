<script setup lang="ts">
/**
 * 手机 · 组织通讯录 sheet
 */
import { computed } from 'vue'
import { imStore as im } from '../../mock/im'

const title = computed(() => {
  if (im.contactsMode.value === 'create_group') return '发起群聊'
  if (im.contactsMode.value === 'add_members') return '添加成员'
  return '通讯录'
})
const multi = computed(() => im.contactsMode.value !== 'dm')

function onRow(id: string) {
  if (multi.value) im.toggleContactPick(id)
  else im.startDmWith(id)
}
</script>

<template>
  <div class="mask" @click.self="im.closeContacts()">
    <div class="sheet">
      <header>
        <button type="button" @click="im.closeContacts()">取消</button>
        <strong>{{ title }}</strong>
        <button
          v-if="multi"
          type="button"
          class="ok"
          @click="im.confirmContactsAction()"
        >
          {{ im.contactsMode.value === 'add_members' ? '添加' : '完成' }}
        </button>
        <span v-else class="pad" />
      </header>
      <input
        v-model="im.contactSearch.value"
        class="search"
        placeholder="搜索同事"
      />
      <div class="body">
        <section v-for="g in im.orgDirectory.value" :key="g.dept">
          <h4>{{ g.dept }}</h4>
          <button
            v-for="p in g.people"
            :key="p.id"
            type="button"
            class="row"
            @click="onRow(p.id)"
          >
            <span class="av">{{ p.name.slice(0, 1) }}</span>
            <span class="meta">
              <strong>{{ p.name }}</strong>
              <small>{{ p.title }}</small>
            </span>
            <i
              v-if="multi"
              class="chk"
              :class="{ on: im.contactPickIds.value.includes(p.id) }"
            />
          </button>
        </section>
        <p v-if="!im.orgDirectory.value.length" class="empty">无匹配</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.mask {
  position: absolute;
  inset: 0;
  z-index: 55;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: flex-end;
}
.sheet {
  width: 100%;
  max-height: 88%;
  background: #ededed;
  border-radius: 12px 12px 0 0;
  display: flex;
  flex-direction: column;
}
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  background: #f7f7f7;
  border-bottom: 0.5px solid rgba(0, 0, 0, 0.06);
}
header button {
  border: none;
  background: transparent;
  color: #576b95;
  font-size: 16px;
}
header .ok {
  color: #07c160;
  font-weight: 650;
}
header strong {
  font-size: 16px;
  color: #000;
}
.pad {
  width: 40px;
}
.search {
  margin: 8px 12px;
  padding: 10px 12px;
  border: none;
  border-radius: 8px;
  background: #fff;
  font-size: 15px;
}
.body {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding-bottom: 20px;
}
h4 {
  margin: 10px 16px 4px;
  font-size: 12px;
  color: #888;
}
.row {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 12px 16px;
  border: none;
  border-bottom: 0.5px solid rgba(0, 0, 0, 0.06);
  background: #fff;
  text-align: left;
}
.av {
  width: 40px;
  height: 40px;
  border-radius: 4px;
  background: #2d9a7f;
  color: #fff;
  display: grid;
  place-items: center;
  font-weight: 700;
  flex: none;
}
.meta {
  flex: 1;
  min-width: 0;
}
.meta strong {
  display: block;
  font-size: 16px;
  color: #111;
  font-weight: 500;
}
.meta small {
  font-size: 12px;
  color: #888;
}
.chk {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 1.5px solid #c6c6c6;
  font-style: normal;
}
.chk.on {
  background: #07c160;
  border-color: #07c160;
}
.empty {
  text-align: center;
  color: #888;
  padding: 32px;
}
</style>
