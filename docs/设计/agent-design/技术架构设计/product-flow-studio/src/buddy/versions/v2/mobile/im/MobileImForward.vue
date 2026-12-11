<script setup lang="ts">
/**
 * 手机 · 转发「发送给」— 最近会话 + 通讯录任意人
 */
import { computed } from 'vue'
import { imStore as im } from '../../mock/im'
import { v2Store as s } from '../../mock/store'

const pack = computed(() => im.forwardPayload.value?.messages ?? [])
const targets = computed(() => im.forwardTargets.value)
const people = computed(() => im.orgDirectory.value)

function line(m: (typeof pack.value)[0]) {
  return im.summariseMsg(m)
}

function pickConv(id: string) {
  im.confirmForward(id, s.jobPack.value)
}

function pickContact(id: string) {
  im.confirmForwardToContact(id, s.jobPack.value)
}
</script>

<template>
  <div class="mask" @click.self="im.forwardOpen.value = false">
    <div class="sheet">
      <header>
        <button type="button" @click="im.forwardOpen.value = false">取消</button>
        <strong>发送给</strong>
        <span class="pad" />
      </header>

      <div class="preview">
        <p class="preview-h">
          将转发
          <b>{{ pack.length || 1 }}</b>
          条到所选会话或联系人
        </p>
        <ul v-if="pack.length">
          <li v-for="m in pack" :key="m.id">
            <template v-if="m.kind === 'image' && m.imageUrl">
              <img :src="m.imageUrl" alt="" />
              <span>{{ line(m) }}</span>
            </template>
            <template v-else-if="m.kind === 'file'">
              <em class="f">{{ m.fileExt || 'FILE' }}</em>
              <span>{{ m.fileName }}</span>
            </template>
            <template v-else>
              <span>{{ line(m) }}</span>
            </template>
          </li>
        </ul>
        <p v-else class="one">{{ im.forwardPayload.value?.text }}</p>
      </div>

      <div class="search-wrap">
        <input
          v-model="im.contactSearch.value"
          type="search"
          placeholder="搜索通讯录姓名 / 部门"
        />
      </div>

      <p class="sec">最近会话</p>
      <button
        v-for="c in targets"
        :key="c.id"
        type="button"
        class="row"
        @click="pickConv(c.id)"
      >
        <div class="av">{{ c.kind === 'group' ? '群' : c.title.slice(0, 1) }}</div>
        <div class="meta">
          <strong>{{ c.title }}</strong>
          <small>{{ c.kind === 'group' ? `群聊 · ${c.memberIds.length} 人` : '单聊' }}</small>
        </div>
        <span class="send">发送</span>
      </button>
      <p v-if="!targets.length" class="empty">暂无其他会话</p>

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
          <div class="av">{{ p.name.slice(0, 1) }}</div>
          <div class="meta">
            <strong>{{ p.name }}</strong>
            <small>{{ p.title }} · {{ g.dept }}</small>
          </div>
          <span class="send">发送</span>
        </button>
      </template>
      <p v-if="!people.length" class="empty">无匹配人员</p>
    </div>
  </div>
</template>

<style scoped>
.mask {
  position: absolute;
  inset: 0;
  z-index: 50;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: flex-end;
}

.sheet {
  width: 100%;
  max-height: 82%;
  overflow: auto;
  background: #ededed;
  border-radius: 12px 12px 0 0;
  padding-bottom: 16px;
}

header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  background: #f7f7f7;
  border-bottom: 0.5px solid rgba(0, 0, 0, 0.06);
  position: sticky;
  top: 0;
  z-index: 1;
}

header button {
  border: none;
  background: transparent;
  color: #576b95;
  font-size: 16px;
}

header strong {
  font-size: 16px;
  color: #000;
}

.pad {
  width: 40px;
}

.preview {
  margin: 10px 12px;
  padding: 10px 12px;
  border-radius: 8px;
  background: #fff;
}

.preview-h {
  margin: 0 0 8px;
  font-size: 13px;
  color: #666;
}

.preview-h b {
  color: #07c160;
}

.preview ul {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 120px;
  overflow: auto;
}

.preview li {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #111;
}

.preview img {
  width: 36px;
  height: 36px;
  object-fit: cover;
  border-radius: 4px;
  flex: none;
}

.f {
  width: 36px;
  height: 36px;
  border-radius: 4px;
  background: #fa9d3b;
  color: #fff;
  font-style: normal;
  font-size: 9px;
  font-weight: 700;
  display: grid;
  place-items: center;
  flex: none;
}

.one {
  margin: 0;
  font-size: 14px;
  color: #111;
}

.search-wrap {
  padding: 0 12px 8px;
}

.search-wrap input {
  width: 100%;
  box-sizing: border-box;
  padding: 10px 12px;
  border: none;
  border-radius: 8px;
  background: #fff;
  font-size: 14px;
}

.sec {
  margin: 8px 14px 4px;
  font-size: 12px;
  color: #888;
}

.dept {
  margin: 6px 14px 0;
  font-size: 11px;
  color: #aaa;
}

.row {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 12px 14px;
  border: none;
  border-bottom: 0.5px solid rgba(0, 0, 0, 0.06);
  background: #fff;
  text-align: left;
  cursor: pointer;
}

.av {
  width: 40px;
  height: 40px;
  border-radius: 4px;
  background: #2d9a7f;
  color: #fff;
  display: grid;
  place-items: center;
  font-size: 14px;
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

.send {
  flex: none;
  padding: 6px 12px;
  border-radius: 4px;
  background: #07c160;
  color: #fff;
  font-size: 13px;
  font-weight: 600;
}

.empty {
  margin: 12px 24px;
  text-align: center;
  color: #888;
  font-size: 14px;
}
</style>
