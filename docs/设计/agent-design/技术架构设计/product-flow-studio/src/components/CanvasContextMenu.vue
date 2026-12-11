<script setup lang="ts">
/**
 * 画布右键菜单 — 空白/节点/连线三种上下文
 */
export type CtxAction =
  | 'add-block'
  | 'add-group'
  | 'duplicate'
  | 'delete'
  | 'delete-edge'

const props = defineProps<{
  x: number
  y: number
  /** 点在已选节点上 */
  hasTarget: boolean
  /** 点在连线上 */
  hasEdgeTarget: boolean
  /** 连线说明（展示用） */
  edgeLabel?: string
  selectedCount: number
}>()

const emit = defineEmits<{
  action: [CtxAction]
  close: []
}>()

function pick(a: CtxAction) {
  emit('action', a)
  emit('close')
}
</script>

<template>
  <div
    class="ctx"
    :style="{ left: `${x}px`, top: `${y}px` }"
    @mousedown.stop
    @contextmenu.prevent
  >
    <!-- 连线右键：只给删线 -->
    <template v-if="hasEdgeTarget">
      <div v-if="edgeLabel" class="hint">连线：{{ edgeLabel }}</div>
      <button type="button" class="danger" @click="pick('delete-edge')">
        删除连线
      </button>
    </template>

    <!-- 空白 / 节点右键 -->
    <template v-else>
      <button type="button" @click="pick('add-block')">新增方块</button>
      <button type="button" @click="pick('add-group')">新增容器</button>
      <div class="sep" />
      <button
        type="button"
        :disabled="!hasTarget && selectedCount === 0"
        @click="pick('duplicate')"
      >
        复制{{ selectedCount ? ` (${selectedCount})` : '' }}
      </button>
      <button
        type="button"
        class="danger"
        :disabled="!hasTarget && selectedCount === 0"
        @click="pick('delete')"
      >
        删除{{ selectedCount ? ` (${selectedCount})` : '' }}
      </button>
    </template>
  </div>
</template>

<style scoped>
.ctx {
  position: fixed;
  z-index: 10000;
  min-width: 148px;
  padding: 6px;
  border-radius: 10px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: #171b24;
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45);
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.hint {
  padding: 6px 12px 4px;
  font-size: 11px;
  color: rgba(232, 230, 225, 0.42);
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.ctx button {
  text-align: left;
  padding: 8px 12px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: rgba(232, 230, 225, 0.88);
  font-size: 13px;
  cursor: pointer;
}
.ctx button:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.06);
  color: #f0d9b0;
}
.ctx button:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}
.ctx button.danger {
  color: #e07a5f;
}
.ctx button.danger:hover:not(:disabled) {
  background: rgba(224, 122, 95, 0.12);
}
.sep {
  height: 1px;
  margin: 4px 6px;
  background: rgba(255, 255, 255, 0.08);
}
</style>
