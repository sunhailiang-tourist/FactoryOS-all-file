<script setup lang="ts">
/**
 * 属性面板 — 节点编辑 + 当前模块闭环说明 + 联动端口摘要
 */
import type { Node } from '@vue-flow/core'
import type { ModuleMeta } from '../shared/contracts/ports'
import { LINK_PORTS } from '../shared/contracts/ports'
import type { FlowNodeData, LayerKind } from '../types/flow'
import { computed } from 'vue'

const props = defineProps<{
  node: Node<FlowNodeData> | null
  module: ModuleMeta
}>()

const emit = defineEmits<{ update: [patch: Partial<FlowNodeData>] }>()

const layers: { id: LayerKind; label: string }[] = [
  { id: 'agents', label: 'Agent' },
  { id: 'admin', label: '管理端' },
  { id: 'desktop', label: '桌面端' },
  { id: 'app', label: 'App' },
  { id: 'port', label: '端口' },
  { id: 'forbid', label: '禁止边' },
]

const relatedPorts = computed(() => {
  if (props.module.id === 'integrate') return LINK_PORTS
  return LINK_PORTS.filter(
    (p) => p.from === props.module.id || p.to === props.module.id,
  )
})

function patch<K extends keyof FlowNodeData>(key: K, value: FlowNodeData[K]) {
  emit('update', { [key]: value })
}
</script>

<template>
  <aside class="panel">
    <div class="who">{{ module.short }} · {{ module.label }}</div>
    <h3>{{ node ? '节点属性' : '模块闭环' }}</h3>

    <template v-if="!node">
      <p class="mute">{{ module.intent }}</p>
      <div class="ok">✓ {{ module.closedCheck }}</div>
      <dl>
        <dt>受众</dt>
        <dd>{{ module.audience }}</dd>
        <dt>对外输出</dt>
        <dd>{{ module.exports }}</dd>
        <dt>对外输入</dt>
        <dd>{{ module.imports }}</dd>
      </dl>
      <div class="ports">
        <div class="pt">本模块相关联动边</div>
        <div v-for="p in relatedPorts" :key="p.id" class="plink" :class="{ bad: p.forbidden }">
          <span class="mono">{{ p.id }}</span>
          {{ p.from }} → {{ p.to }} · {{ p.payload }}
        </div>
      </div>
    </template>

    <template v-else-if="node?.data">
      <label>编号</label>
      <input :value="node.data.code" @input="patch('code', ($event.target as HTMLInputElement).value)" />
      <label>标题</label>
      <input :value="node.data.title" @input="patch('title', ($event.target as HTMLInputElement).value)" />
      <label>职责</label>
      <textarea
        rows="3"
        :value="node.data.summary"
        @input="patch('summary', ($event.target as HTMLTextAreaElement).value)"
      />
      <label>分层</label>
      <select
        :value="node.data.layer"
        @change="patch('layer', ($event.target as HTMLSelectElement).value as LayerKind)"
      >
        <option v-for="l in layers" :key="l.id" :value="l.id">{{ l.label }}</option>
      </select>
      <label>IN</label>
      <input :value="node.data.input ?? ''" @input="patch('input', ($event.target as HTMLInputElement).value)" />
      <label>OUT</label>
      <input :value="node.data.output ?? ''" @input="patch('output', ($event.target as HTMLInputElement).value)" />
    </template>
  </aside>
</template>

<style scoped>
.panel {
  width: 300px;
  flex: none;
  background: #12151c;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 16px;
  padding: 18px 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  overflow: auto;
}
.who {
  font-size: 10px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: rgba(232, 230, 225, 0.32);
}
h3 {
  margin: 0 0 4px;
  font-family: 'Instrument Serif', Georgia, serif;
  font-weight: 400;
  font-size: 22px;
}
.mute {
  margin: 0;
  font-size: 13px;
  color: rgba(232, 230, 225, 0.55);
  line-height: 1.6;
}
.ok {
  margin-top: 8px;
  padding: 10px;
  border-radius: 10px;
  background: rgba(107, 203, 138, 0.08);
  border: 1px solid rgba(107, 203, 138, 0.28);
  font-size: 12px;
  color: #6bcb8a;
  line-height: 1.5;
}
dl { margin: 12px 0 0; font-size: 12px; }
dt {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
  color: rgba(232, 230, 225, 0.32);
  margin-top: 10px;
}
dd {
  margin: 4px 0 0;
  color: rgba(232, 230, 225, 0.55);
  line-height: 1.5;
}
.ports { margin-top: 14px; }
.pt {
  font-size: 10px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: rgba(232, 230, 225, 0.32);
  margin-bottom: 8px;
}
.plink {
  font-size: 11px;
  color: rgba(232, 230, 225, 0.55);
  padding: 6px 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  line-height: 1.4;
}
.plink.bad { color: #e07a5f; }
.plink .mono {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
  margin-right: 6px;
  color: rgba(232, 230, 225, 0.4);
}
label {
  font-size: 10px;
  color: rgba(232, 230, 225, 0.35);
  margin-top: 6px;
}
input, textarea, select {
  width: 100%;
  background: #0e1118;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  color: #e8e6e1;
  padding: 8px 10px;
  font-family: inherit;
  font-size: 12px;
  resize: vertical;
}
</style>
