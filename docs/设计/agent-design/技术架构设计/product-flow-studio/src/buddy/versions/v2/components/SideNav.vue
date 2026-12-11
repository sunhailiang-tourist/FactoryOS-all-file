<script setup lang="ts">
/**
 * 第二版侧栏 — WorkBuddy + 沟通 IM
 */
import { computed } from 'vue'
import { v2Store as s } from '../mock/store'
import { imStore } from '../mock/im'
import type { SideNavKey } from '../mock/types'

const imUnread = computed(() => imStore.unreadTotal.value)

function selectThread(id: string) {
  s.selectThread(id)
}

function go(key: SideNavKey) {
  s.setSideNav(key)
}
</script>

<template>
  <aside class="side">
    <button type="button" class="discover" disabled title="占位">发现应用 ▾</button>

    <button type="button" class="new-task" @click="s.newThread()">＋ 新建任务</button>

    <nav class="nav">
      <button
        type="button"
        class="nav-row"
        :class="{ on: s.sideNavKey.value === 'assistant' }"
        @click="go('assistant')"
      >
        <span>助理</span>
      </button>

      <button
        type="button"
        class="nav-row"
        :class="{ on: s.sideNavKey.value === 'im' }"
        @click="go('im')"
      >
        <span>沟通</span>
        <em v-if="imUnread">{{ imUnread > 9 ? '9+' : imUnread }}</em>
      </button>

      <button
        v-if="s.canSeeObserve.value"
        type="button"
        class="nav-row"
        :class="{ on: s.sideNavKey.value === 'observe' }"
        @click="go('observe')"
      >
        <span>工作记录</span>
        <em v-if="s.blockedCount.value > 0">{{ s.blockedCount.value }}</em>
      </button>

      <button
        type="button"
        class="nav-row"
        :class="{ on: s.sideNavKey.value === 'project' }"
        @click="go('project')"
      >
        <span>项目</span>
      </button>

      <button
        type="button"
        class="nav-row"
        :class="{ on: s.sideNavKey.value === 'experts' }"
        @click="go('experts')"
      >
        <span>专家·技能·连接器</span>
      </button>

      <button
        type="button"
        class="nav-row muted"
        :class="{ on: s.sideNavKey.value === 'schedule' }"
        @click="go('schedule')"
      >
        <span>定时任务</span>
        <i>占位</i>
      </button>

      <button
        type="button"
        class="nav-row"
        :class="{ on: s.sideNavKey.value === 'library' }"
        @click="go('library')"
      >
        <span>资料库</span>
      </button>

      <button
        type="button"
        class="nav-row muted"
        :class="{ on: s.sideNavKey.value === 'more' }"
        @click="go('more')"
      >
        <span>更多</span>
        <i>灵感</i>
      </button>
    </nav>

    <div v-if="s.sideNavKey.value === 'assistant'" class="thread-block">
      <div class="section-label">任务 / 会话</div>
      <div class="thread-list">
        <button
          v-for="t in s.visibleThreads.value"
          :key="t.id"
          type="button"
          class="thread"
          :class="{ on: t.id === s.activeThreadId.value }"
          @click="selectThread(t.id)"
        >
          {{ t.title }}
        </button>
        <p v-if="!s.visibleThreads.value.length" class="empty-tip">
          {{ s.isFreshThread() ? '直接在对话里开始即可' : '暂无任务 · 点击上方开始新任务' }}
        </p>
      </div>
    </div>

    <div class="foot">
      <div class="who">
        <span class="avatar">{{ s.accountLabel.value.slice(0, 1) }}</span>
        <div>
          <strong>{{ s.meName.value }}</strong>
          <small v-if="s.isEnterprise.value">{{ s.orgRoleLabel.value }} · {{ s.jobLabel.value }}</small>
          <small v-else>普通用户</small>
        </div>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.side {
  width: 232px;
  flex: none;
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 10px 10px 12px;
  border-right: 1px solid rgba(55, 75, 80, 0.12);
  background: rgba(255, 255, 255, 0.62);
  min-height: 0;
}

.discover {
  align-self: flex-start;
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid rgba(55, 75, 80, 0.14);
  background: #fff;
  font-size: 11px;
  color: #7a868f;
  opacity: 0.85;
  cursor: default;
}

.new-task {
  padding: 9px 12px;
  border-radius: 8px;
  background: #1a2228;
  color: #fff;
  font-size: 13px;
  font-weight: 600;
}

.nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 8px;
  font-size: 13px;
  color: #2f3d48;
  text-align: left;
}

.nav-row:hover {
  background: rgba(45, 154, 127, 0.1);
}

.nav-row.on {
  background: rgba(45, 154, 127, 0.14);
  font-weight: 650;
}

.nav-row.muted i,
.nav-row i {
  font-style: normal;
  font-size: 10px;
  color: #8a949c;
  font-weight: 400;
}

.nav-row em {
  min-width: 16px;
  height: 16px;
  padding: 0 5px;
  border-radius: 8px;
  background: #e25555;
  color: #fff;
  font-size: 10px;
  font-style: normal;
  line-height: 16px;
  text-align: center;
}

.thread-block {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  margin-top: 4px;
  border-top: 1px solid rgba(55, 75, 80, 0.08);
  padding-top: 8px;
}

.section-label {
  padding: 0 6px 4px;
  font-size: 11px;
  color: #5a6670;
  letter-spacing: 0.04em;
}

.thread-list {
  flex: 1;
  min-height: 0;
  overflow: auto;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.thread {
  text-align: left;
  padding: 8px 10px;
  border-radius: 8px;
  font-size: 12.5px;
  color: #2f3d48;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.thread.on,
.thread:hover {
  background: rgba(45, 154, 127, 0.12);
  color: #1a2228;
}

.empty-tip {
  margin: 16px 8px;
  font-size: 12px;
  color: #7a868f;
  text-align: center;
  line-height: 1.5;
}

.foot {
  margin-top: auto;
  padding-top: 8px;
  border-top: 1px solid rgba(55, 75, 80, 0.08);
}

.who {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 6px;
}

.avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #2a7a66;
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  display: grid;
  place-items: center;
  flex: none;
}

.who strong {
  display: block;
  font-size: 12.5px;
  color: #1a2228;
}

.who small {
  display: block;
  font-size: 10.5px;
  color: #5a6670;
}
</style>
