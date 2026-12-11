<script setup lang="ts">
/**
 * 端口节点 — 模块边界上的 IN/OUT，联动契约可见
 */
import { Handle, Position } from '@vue-flow/core'
import type { FlowNodeData } from '../types/flow'

defineProps<{ data: FlowNodeData }>()
</script>

<template>
  <div class="port" :class="{ forbid: data.forbidden }">
    <Handle type="target" :position="Position.Left" class="h" />
    <div class="row">
      <span class="badge">{{ data.port || 'PORT' }}</span>
      <span class="code mono">{{ data.code }}</span>
    </div>
    <div class="title">{{ data.title }}</div>
    <p>{{ data.summary }}</p>
    <Handle type="source" :position="Position.Right" class="h" />
  </div>
</template>

<style scoped>
.port {
  background: #10141c;
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: 10px;
  padding: 10px 12px;
  min-width: 160px;
}
.port.forbid {
  border-color: rgba(224, 122, 95, 0.55);
  border-style: dashed;
}
.row { display: flex; gap: 8px; align-items: center; margin-bottom: 4px; }
.badge {
  font-family: 'JetBrains Mono', monospace;
  font-size: 9px;
  padding: 2px 6px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.06);
  color: rgba(232, 230, 225, 0.55);
}
.code { font-size: 10px; color: rgba(232, 230, 225, 0.35); }
.title { font-size: 12px; font-weight: 600; }
p { margin: 4px 0 0; font-size: 11px; color: rgba(232, 230, 225, 0.55); line-height: 1.4; }
.h {
  width: 8px; height: 8px;
  background: rgba(255, 255, 255, 0.45);
  border: 1px solid #0b0d12;
}
</style>
