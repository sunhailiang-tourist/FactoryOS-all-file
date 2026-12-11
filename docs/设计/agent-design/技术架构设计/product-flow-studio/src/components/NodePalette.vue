<script setup lang="ts">
/**
 * 节点调色板 — 按当前模块语义拖入
 */
import type { LayerKind } from '../types/flow'

defineProps<{ moduleLayer: LayerKind }>()

const extras: { layer: LayerKind; title: string; code: string; asPort?: boolean; forbidden?: boolean }[] = [
  { layer: 'port', title: '端口 IN/OUT', code: 'PORT', asPort: true },
  { layer: 'forbid', title: '禁止边', code: '✕', forbidden: true },
]

function onDragStart(
  ev: DragEvent,
  layer: LayerKind,
  title: string,
  code: string,
  opts?: { asPort?: boolean; forbidden?: boolean },
) {
  if (!ev.dataTransfer) return
  ev.dataTransfer.setData(
    'application/vueflow',
    JSON.stringify({ layer, title, code, ...opts }),
  )
  ev.dataTransfer.effectAllowed = 'move'
}
</script>

<template>
  <div class="palette">
    <div class="label">拖入</div>
    <div
      class="item"
      :class="moduleLayer"
      draggable="true"
      @dragstart="onDragStart($event, moduleLayer, '本模块节点', '+')"
    >
      <span class="mono">+</span> 本模块能力
    </div>
    <div
      v-for="it in extras"
      :key="it.code"
      class="item"
      :class="it.layer"
      draggable="true"
      @dragstart="onDragStart($event, it.layer, it.title, it.code, it)"
    >
      <span class="mono">{{ it.code }}</span>
      {{ it.title }}
    </div>
  </div>
</template>

<style scoped>
.palette {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}
.label {
  font-size: 10px;
  color: rgba(232, 230, 225, 0.32);
  letter-spacing: 0.12em;
  text-transform: uppercase;
  margin-right: 4px;
}
.item {
  font-size: 11px;
  padding: 6px 10px;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: #171b24;
  cursor: grab;
  display: inline-flex;
  gap: 8px;
  align-items: center;
}
.item:active { cursor: grabbing; }
.item.agents { border-color: rgba(167, 139, 250, 0.45); }
.item.admin { border-color: rgba(91, 141, 239, 0.45); }
.item.desktop { border-color: rgba(61, 186, 156, 0.45); }
.item.app { border-color: rgba(201, 162, 39, 0.45); }
.item.port { border-color: rgba(255, 255, 255, 0.25); }
.item.forbid { border-color: rgba(224, 122, 95, 0.45); border-style: dashed; }
.mono {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
  color: rgba(232, 230, 225, 0.4);
}
</style>
