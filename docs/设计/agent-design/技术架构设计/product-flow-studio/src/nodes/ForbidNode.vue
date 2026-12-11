<script setup lang="ts">
/**
 * 禁止边节点 — 能力边界显式拒绝
 */
import { Handle, Position } from '@vue-flow/core'
import type { FlowNodeData } from '../types/flow'

defineProps<{ data: FlowNodeData }>()
</script>

<template>
  <div class="forbid">
    <Handle type="target" :position="Position.Left" class="h" />
    <div class="badge">禁止</div>
    <div class="code mono">{{ data.code }}</div>
    <div class="title">{{ data.title }}</div>
    <p>{{ data.summary }}</p>
    <Handle type="source" :position="Position.Right" class="h" />
  </div>
</template>

<style scoped>
.forbid {
  background: rgba(224, 122, 95, 0.08);
  border: 1px dashed rgba(224, 122, 95, 0.55);
  border-radius: 12px;
  padding: 12px;
  min-width: 0;
  width: 100%;
  box-sizing: border-box;
}
.badge {
  display: inline-block;
  font-size: 10px;
  color: #e07a5f;
  border: 1px solid rgba(224, 122, 95, 0.4);
  padding: 1px 6px;
  border-radius: 4px;
  margin-bottom: 6px;
}
.code { font-size: 10px; color: rgba(232, 230, 225, 0.35); }
.title { font-size: 13px; font-weight: 600; color: #e07a5f; margin: 4px 0; }
p { margin: 0; font-size: 11px; color: rgba(232, 230, 225, 0.55); line-height: 1.45; }
.h {
  width: 8px; height: 8px;
  background: #e07a5f;
  border: 1px solid #0b0d12;
}
</style>
