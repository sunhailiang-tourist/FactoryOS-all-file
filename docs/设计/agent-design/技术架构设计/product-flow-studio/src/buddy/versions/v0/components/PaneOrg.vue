<script setup lang="ts">
/**
 * 组织通讯录 — 树 + 发起 IM
 */
import { computed } from 'vue'
import { buddyStore } from '../mock/warehouse'
import type { OrgNode } from '../mock/types'

const s = buddyStore

type Flat = { id: string; name: string; title?: string; depth: number; leaf: boolean }

const rows = computed(() => {
  const out: Flat[] = []
  const walk = (n: OrgNode, depth: number) => {
    out.push({
      id: n.id,
      name: n.name,
      title: n.title,
      depth,
      leaf: !!n.title,
    })
    n.children?.forEach((c) => walk(c, depth + 1))
  }
  walk(s.org, 0)
  return out
})

const selected = computed(() => rows.value.find((r) => r.id === s.selectedOrgId.value))
</script>

<template>
  <div class="org">
    <aside class="tree">
      <h3>组织</h3>
      <button
        v-for="r in rows"
        :key="r.id"
        type="button"
        class="node"
        :class="{ on: s.selectedOrgId.value === r.id, dept: !r.leaf && r.depth > 0 }"
        :style="{ paddingLeft: `${10 + r.depth * 14}px` }"
        @click="s.selectOrg(r.id)"
      >
        <strong>{{ r.name }}</strong>
        <span v-if="r.title">{{ r.title }}</span>
      </button>
    </aside>

    <section class="detail">
      <template v-if="selected">
        <h3>{{ selected.name }}</h3>
        <p v-if="selected.title" class="title">{{ selected.title }}</p>
        <p v-else class="title">部门 / 节点</p>
        <button
          v-if="selected.leaf"
          type="button"
          class="primary"
          @click="s.startImWithOrg(selected.name)"
        >
          发起会话
        </button>
        <p v-else class="mute">选择人员可发起钉钉式单聊（Mock）</p>
      </template>
    </section>
  </div>
</template>

<style scoped>
.org {
  display: flex;
  height: 100%;
}

.tree {
  width: 280px;
  flex: none;
  overflow: auto;
  padding: 14px 8px;
  border-right: 1px solid rgba(255, 255, 255, 0.07);
}

.tree h3,
.detail h3 {
  margin: 0 0 10px;
  font-size: 13px;
  padding-left: 8px;
}

.node {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  width: 100%;
  padding: 8px 10px;
  border-radius: 8px;
  text-align: left;
  margin-bottom: 2px;
}

.node.on {
  background: rgba(61, 186, 156, 0.12);
}

.node strong {
  font-size: 13px;
}

.node span {
  font-size: 11px;
  /* 次要文案：跟随壳层主题变量，日间可读 */
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
}

.node.dept strong {
  color: var(--bb-text-soft, rgba(232, 230, 225, 0.82));
}

.detail {
  flex: 1;
  padding: 24px;
}

.title {
  margin: 0 0 16px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
  font-size: 13px;
}

.primary {
  padding: 9px 16px;
  border-radius: 8px;
  background: #3dba9c;
  color: #0b0d12;
  font-weight: 600;
  font-size: 13px;
}

.mute {
  font-size: 13px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
}
</style>
