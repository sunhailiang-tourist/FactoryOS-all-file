<script setup lang="ts">
/**
 * PC · 转发选择器 — 最近会话 + 通讯录任意人（无单聊则先建再发）
 */
import { computed } from 'vue'
import { imStore as im } from '../../mock/im'
import { v2Store as s } from '../../mock/store'

const pack = computed(() => im.forwardPayload.value?.messages ?? [])
const targets = computed(() => im.forwardTargets.value)
const people = computed(() => im.orgDirectory.value)

function pickConv(id: string) {
  im.confirmForward(id, s.jobPack.value)
}

function pickContact(id: string) {
  im.confirmForwardToContact(id, s.jobPack.value)
}
</script>

<template>
  <div class="mask" @click.self="im.forwardOpen.value = false">
    <div class="card">
      <header>
        <strong>转发到</strong>
        <button type="button" @click="im.forwardOpen.value = false">×</button>
      </header>
      <p class="payload">{{ im.forwardPayload.value?.text }}</p>
      <ul v-if="pack.length" class="pack">
        <li v-for="m in pack" :key="m.id">{{ im.summariseMsg(m) }}</li>
      </ul>
      <p class="hint">可选最近会话，或通讯录中任意一人（尚无单聊会自动建立）</p>

      <input
        v-model="im.contactSearch.value"
        class="search"
        type="search"
        placeholder="搜索姓名 / 部门 / 职位"
      />

      <p class="sec">最近会话</p>
      <button
        v-for="c in targets"
        :key="c.id"
        type="button"
        class="row"
        @click="pickConv(c.id)"
      >
        <span>{{ c.kind === 'group' ? '[群] ' : '' }}{{ c.title }}</span>
        <em>发送</em>
      </button>
      <p v-if="!targets.length" class="empty-inline">暂无其他会话</p>

      <p class="sec">通讯录</p>
      <template v-for="g in people" :key="g.dept">
        <p class="dept">{{ g.dept }}</p>
        <button
          v-for="p in g.people"
          :key="p.id"
          type="button"
          class="row"
          @click="pickContact(p.id)"
        >
          <span class="who">
            <i class="av">{{ p.name.slice(0, 1) }}</i>
            <span>
              <b>{{ p.name }}</b>
              <small>{{ p.title }}</small>
            </span>
          </span>
          <em>发送</em>
        </button>
      </template>
      <p v-if="!people.length" class="empty-inline">无匹配人员</p>
    </div>
  </div>
</template>

<style scoped>
.mask {
  position: absolute;
  inset: 0;
  z-index: 8;
  background: rgba(20, 28, 32, 0.28);
  display: grid;
  place-items: center;
}

.card {
  width: min(420px, 92%);
  max-height: 78%;
  overflow: auto;
  background: #fff;
  border-radius: 12px;
  padding: 14px;
  box-shadow: 0 16px 40px rgba(20, 40, 50, 0.2);
}

header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

header button {
  border: none;
  background: transparent;
  font-size: 18px;
  cursor: pointer;
}

.payload {
  margin: 0 0 6px;
  font-size: 13px;
  color: #1a2228;
  font-weight: 600;
}

.pack {
  margin: 0 0 8px;
  padding: 8px 10px;
  list-style: none;
  background: #f7f9f8;
  border-radius: 8px;
  max-height: 100px;
  overflow: auto;
}

.pack li {
  font-size: 12px;
  color: #2f3d48;
  padding: 3px 0;
  border-bottom: 1px dashed rgba(55, 75, 80, 0.08);
}

.pack li:last-child {
  border-bottom: none;
}

.hint {
  margin: 0 0 10px;
  font-size: 11px;
  color: #5a6670;
}

.search {
  width: 100%;
  box-sizing: border-box;
  margin: 0 0 10px;
  padding: 8px 10px;
  border: 1px solid rgba(55, 75, 80, 0.14);
  border-radius: 8px;
  font-size: 13px;
}

.sec {
  margin: 10px 0 6px;
  font-size: 11px;
  font-weight: 700;
  color: #6a7882;
  letter-spacing: 0.02em;
}

.dept {
  margin: 6px 0 4px;
  font-size: 11px;
  color: #8a969e;
}

.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  text-align: left;
  padding: 10px 12px;
  margin-bottom: 4px;
  border-radius: 8px;
  border: 1px solid rgba(55, 75, 80, 0.1);
  background: #f7f9f8;
  font-size: 13px;
  color: #1a2228;
  cursor: pointer;
}

.who {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.who b {
  display: block;
  font-weight: 600;
}

.who small {
  display: block;
  font-size: 11px;
  color: #6a7882;
}

.av {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  background: #2d9a7f;
  color: #fff;
  display: grid;
  place-items: center;
  font-style: normal;
  font-size: 12px;
  font-weight: 700;
  flex: none;
}

.row em {
  font-style: normal;
  font-size: 12px;
  color: #fff;
  background: #2d9a7f;
  padding: 4px 10px;
  border-radius: 6px;
  font-weight: 600;
  flex: none;
}

.row:hover {
  background: rgba(45, 154, 127, 0.12);
}

.empty-inline {
  margin: 0 0 8px;
  font-size: 12px;
  color: #8a969e;
}
</style>
