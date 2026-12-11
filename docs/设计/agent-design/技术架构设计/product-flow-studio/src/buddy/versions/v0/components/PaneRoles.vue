<script setup lang="ts">
/**
 * 角色台 — OA / 财务 / MES / 企业管理任务
 */
import { buddyStore } from '../mock/warehouse'
import type { RoleLane } from '../mock/types'

const s = buddyStore

const lanes: RoleLane[] = ['oa', 'finance', 'mes', 'admin']

const statusMap: Record<string, string> = {
  todo: '待办',
  doing: '进行中',
  done: '完成',
}
</script>

<template>
  <div class="roles">
    <div class="tabs">
      <button
        v-for="lane in lanes"
        :key="lane"
        type="button"
        :class="{ on: s.roleLane.value === lane }"
        @click="s.roleLane.value = lane"
      >
        {{ s.LANE_LABEL[lane] }}
      </button>
    </div>

    <ul class="tasks">
      <li v-for="t in s.roleLaneTasks.value" :key="t.id">
        <div>
          <strong>{{ t.title }}</strong>
          <span>{{ t.system }} · {{ statusMap[t.status] }}</span>
        </div>
        <button
          type="button"
          :disabled="t.status === 'done'"
          @click="s.advanceRoleTask(t.id)"
        >
          {{ t.status === 'done' ? '已完成' : t.status === 'todo' ? '开始' : '完成' }}
        </button>
      </li>
      <li v-if="!s.roleLaneTasks.value.length" class="empty">本角色暂无 Mock 任务</li>
    </ul>
  </div>
</template>

<style scoped>
.roles {
  padding: 18px 20px;
  height: 100%;
  overflow: auto;
}

.tabs {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.tabs button {
  padding: 7px 12px;
  border-radius: 8px;
  font-size: 12px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.tabs button.on {
  color: #0b0d12;
  background: #c9a227;
  border-color: transparent;
  font-weight: 600;
}

.tasks {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.tasks li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.06);
}

.tasks strong {
  display: block;
  font-size: 13px;
  margin-bottom: 4px;
}

.tasks span {
  font-size: 11px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
}

.tasks button {
  flex: none;
  padding: 6px 12px;
  border-radius: 6px;
  background: rgba(61, 186, 156, 0.2);
  color: #3dba9c;
  font-size: 12px;
}

.tasks button:disabled {
  opacity: 0.4;
  cursor: default;
}

.empty {
  justify-content: center;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
  font-size: 13px;
}
</style>
