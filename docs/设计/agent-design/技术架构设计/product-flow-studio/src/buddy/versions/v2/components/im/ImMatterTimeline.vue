<script setup lang="ts">
/**
 * AI 推动群 · 事项进度细轨：箭头串联 · 横滑贴尾 · 可点定位
 */
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { imStore as im } from '../../mock/im'
import type { MatterTimelineEvent } from '../../mock/im/types'

const conv = computed(() => im.activeConv.value)
const events = computed(() => conv.value?.timeline ?? [])
const scroller = ref<HTMLElement | null>(null)

function toneOf(ev: MatterTimelineEvent) {
  return im.timelineTone(ev)
}

function isCurrent(i: number) {
  const c = conv.value
  if (!c || !events.value.length) return false
  if (c.lifecycle === 'closed' || c.lifecycle === 'settling') return false
  return i === events.value.length - 1 && toneOf(events.value[i]!) === 'ok'
}

function isDone(i: number) {
  const c = conv.value
  if (!c) return false
  if (c.lifecycle === 'closed') return true
  const ev = events.value[i]
  if (!ev) return false
  if (toneOf(ev) !== 'ok') return false
  return i < events.value.length - 1
}

function mark(ev: MatterTimelineEvent, i: number) {
  const tone = toneOf(ev)
  if (tone === 'error') return '?'
  if (tone === 'warn') return '!'
  if (isDone(i)) return '✓'
  return String(i + 1)
}

function tip(ev: MatterTimelineEvent) {
  const when = im.formatCaseTime(ev.at)
  const tone = toneOf(ev)
  const tag = tone === 'error' ? '异常' : tone === 'warn' ? '警告' : '节点'
  return `${tag} · ${ev.label}\n${ev.actorName} · ${when}${ev.brief ? `\n${ev.brief}` : ''}`
}

function pinTail() {
  nextTick(() => {
    const el = scroller.value
    if (!el) return
    el.scrollLeft = el.scrollWidth
  })
}

onMounted(pinTail)
watch(
  () => [conv.value?.id, events.value.length, events.value.at(-1)?.id],
  pinTail,
)
</script>

<template>
  <div
    v-if="im.isAiPush(conv) && events.length"
    class="matter-timeline"
  >
    <div class="tl-head">
      事项进度
      <em v-if="conv?.lifecycle === 'timeout_abnormal'" class="tl-hang">警告可续</em>
    </div>
    <div ref="scroller" class="tl-scroll" role="list">
      <div class="tl-track">
        <template v-for="(ev, i) in events" :key="ev.id">
          <button
            type="button"
            class="tl-node"
            :class="{
              done: isDone(i),
              current: isCurrent(i),
              warn: toneOf(ev) === 'warn',
              error: toneOf(ev) === 'error',
            }"
            role="listitem"
            :title="tip(ev)"
            @click="im.jumpToTimeline(ev)"
          >
            <i class="tl-dot">{{ mark(ev, i) }}</i>
            <strong class="tl-lab">{{ ev.label }}</strong>
            <span class="tl-tip" role="tooltip">{{ tip(ev) }}</span>
          </button>
          <i v-if="i < events.length - 1" class="tl-arrow" aria-hidden="true" />
        </template>
      </div>
    </div>
  </div>
</template>

<style scoped>
.matter-timeline {
  padding: 8px 14px 8px;
  background: #f3f7f5;
  border-bottom: 1px solid rgba(55, 75, 80, 0.06);
}

.tl-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.02em;
  color: #1a6b56;
}

.tl-hang {
  font-style: normal;
  font-weight: 600;
  font-size: 10px;
  color: #c27803;
}

.tl-scroll {
  overflow-x: auto;
  overflow-y: hidden;
  margin: 0 -4px;
  padding: 2px 4px 4px;
  scrollbar-width: thin;
  -webkit-overflow-scrolling: touch;
}

.tl-track {
  display: flex;
  align-items: center;
  width: max-content;
  min-width: 100%;
}

.tl-node {
  position: relative;
  flex: 0 0 auto;
  width: 4.5rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 2px 0 0;
  border: none;
  background: transparent;
  cursor: pointer;
  font: inherit;
  color: inherit;
}

.tl-arrow {
  flex: 0 0 auto;
  width: 10px;
  height: 10px;
  margin: 0 1px 14px;
  border-top: 1.5px solid #b7cdc6;
  border-right: 1.5px solid #b7cdc6;
  transform: rotate(45deg);
  opacity: 0.85;
}

.tl-node:hover,
.tl-node:focus-visible {
  outline: none;
}

.tl-dot {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #d5e6df;
  color: #1a5c4c;
  font-size: 10px;
  font-weight: 800;
  font-style: normal;
  line-height: 1;
}

.tl-node.done .tl-dot {
  background: #2d9a7f;
  color: #fff;
}

.tl-node.current .tl-dot {
  background: #f59e0b;
  color: #fff;
  box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.22);
}

.tl-node.warn .tl-dot {
  background: #e6b422;
  color: #fff;
}

.tl-node.error .tl-dot {
  background: #c43c3c;
  color: #fff;
}

.tl-lab {
  max-width: 100%;
  font-size: 11px;
  font-weight: 650;
  color: #3d5a52;
  line-height: 1.2;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tl-node.current .tl-lab {
  color: #c27803;
}

.tl-node.warn .tl-lab {
  color: #9a6b00;
}

.tl-node.error .tl-lab {
  color: #a12424;
}

.tl-tip {
  display: none;
  position: absolute;
  z-index: 8;
  left: 50%;
  top: calc(100% + 4px);
  transform: translateX(-50%);
  width: max-content;
  max-width: 200px;
  padding: 7px 9px;
  border-radius: 8px;
  background: rgba(26, 34, 40, 0.92);
  color: #fff;
  font-size: 11px;
  font-weight: 500;
  line-height: 1.45;
  white-space: pre-line;
  text-align: left;
  pointer-events: none;
  box-shadow: 0 8px 20px rgba(20, 40, 50, 0.18);
}

.tl-node:hover .tl-tip,
.tl-node:focus-visible .tl-tip {
  display: block;
}

@media (max-width: 480px) {
  .matter-timeline {
    padding: 6px 10px 6px;
  }

  .tl-head {
    margin-bottom: 4px;
    font-size: 10px;
  }

  .tl-node {
    width: 3.6rem;
    gap: 3px;
  }

  .tl-arrow {
    width: 8px;
    height: 8px;
    margin-bottom: 12px;
  }

  .tl-dot {
    width: 16px;
    height: 16px;
    font-size: 9px;
  }

  .tl-node.current .tl-dot {
    box-shadow: 0 0 0 2px rgba(245, 158, 11, 0.22);
  }

  .tl-lab {
    font-size: 10px;
  }
}
</style>
