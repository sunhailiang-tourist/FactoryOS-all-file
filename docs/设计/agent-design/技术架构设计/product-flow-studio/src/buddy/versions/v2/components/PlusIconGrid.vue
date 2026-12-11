<script setup lang="ts">
/**
 * + 面板宫格
 * phone：微信 4×2 / 页（空槽占位）
 * pc：固定砖块居左 · 先一排 · 排满两排 · 超两排左右滑
 * 仅布局；入口动作由上游传入
 */
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'

export interface PlusGridItem {
  id: string
  label: string
  /** ps-ico 修饰类：cam / album / file / call / record */
  ico: string
  onClick: () => void
}

const props = withDefaults(
  defineProps<{
    items: PlusGridItem[]
    /** phone=微信宫格 · pc=桌面居左自适应 */
    variant?: 'phone' | 'pc'
    /** phone 默认 8；pc 由列数×2 覆盖 */
    pageSize?: number
    /**
     * 高度随条目自适应：≤每行列数只一排，最多两排，再多翻页
     * 手机沟通 / 助理加号均建议 true
     */
    adaptiveRows?: boolean
    /** 固定每行列数（如手机助理=4）；不传则 PC 按宽度测算 */
    cols?: number
  }>(),
  { variant: 'phone', pageSize: 8, adaptiveRows: false },
)

const wrapEl = ref<HTMLElement | null>(null)
const scroller = ref<HTMLElement | null>(null)
const pageIndex = ref(0)
/** 每行可放几个 */
const colsPerRow = ref(6)

const CELL_W = 72
const CELL_GAP = 16
const PAD_X = 32

const isPc = computed(() => props.variant === 'pc')
const isAdaptive = computed(() => isPc.value || props.adaptiveRows)

const effectiveCols = computed(() => {
  if (props.cols != null && props.cols > 0) return props.cols
  if (!isPc.value) return 4
  return Math.max(1, colsPerRow.value)
})

const effectivePageSize = computed(() => {
  if (isAdaptive.value) return effectiveCols.value * 2
  return props.pageSize
})

/** 非自适应 phone：空槽撑满两排；自适应：只放真实项 */
const pages = computed(() => {
  const size = effectivePageSize.value
  const raw = props.items
  const pageCount = Math.max(1, Math.ceil(Math.max(raw.length, 1) / size))
  const out: (PlusGridItem | null)[][] = []
  for (let p = 0; p < pageCount; p++) {
    const slice = raw.slice(p * size, p * size + size)
    if (isAdaptive.value) {
      out.push(slice)
    } else {
      const slots: (PlusGridItem | null)[] = [...slice]
      while (slots.length < size) slots.push(null)
      out.push(slots)
    }
  }
  return out
})

const pageCount = computed(() => pages.value.length)

/** ≤一排列数 → 只留一排高度 */
const preferOneRow = computed(() => {
  if (!isAdaptive.value) return false
  return props.items.length <= effectiveCols.value
})

function measureCols() {
  if (props.cols != null && props.cols > 0) {
    colsPerRow.value = props.cols
    return
  }
  if (!isPc.value) {
    colsPerRow.value = 4
    return
  }
  const el = wrapEl.value
  if (!el) return
  const w = el.clientWidth
  if (!w) return
  colsPerRow.value = Math.max(1, Math.floor((w - PAD_X + CELL_GAP) / (CELL_W + CELL_GAP)))
}

function onScroll() {
  const el = scroller.value
  if (!el || !el.clientWidth) return
  pageIndex.value = Math.round(el.scrollLeft / el.clientWidth)
}

function goPage(i: number) {
  const el = scroller.value
  if (!el) return
  el.scrollTo({ left: i * el.clientWidth, behavior: 'smooth' })
}

let ro: ResizeObserver | null = null

onMounted(() => {
  scroller.value?.addEventListener('scroll', onScroll, { passive: true })
  measureCols()
  if (typeof ResizeObserver !== 'undefined' && wrapEl.value) {
    ro = new ResizeObserver(() => {
      measureCols()
    })
    ro.observe(wrapEl.value)
  }
})

onUnmounted(() => {
  scroller.value?.removeEventListener('scroll', onScroll)
  ro?.disconnect()
})

watch(
  () => props.items.length,
  async () => {
    pageIndex.value = 0
    await nextTick()
    measureCols()
    scroller.value?.scrollTo({ left: 0 })
  },
)
</script>

<template>
  <div
    ref="wrapEl"
    class="plus-grid-wrap"
    :class="[variant, { 'one-row': preferOneRow, adaptive: isAdaptive }]"
  >
    <div ref="scroller" class="plus-pages">
      <div
        v-for="(page, pi) in pages"
        :key="pi"
        class="plus-page"
        :class="{
          'one-row': isAdaptive && page.length <= effectiveCols,
        }"
      >
        <button
          v-for="(it, ii) in page"
          :key="it?.id ?? `empty-${pi}-${ii}`"
          type="button"
          class="plus-cell"
          :class="{ empty: !it }"
          :disabled="!it"
          :tabindex="it ? 0 : -1"
          @click="it?.onClick()"
        >
          <template v-if="it">
            <span class="ps-ico" :class="it.ico" aria-hidden="true" />
            <em>{{ it.label }}</em>
          </template>
        </button>
      </div>
    </div>
    <div v-if="pageCount > 1" class="plus-dots" role="tablist">
      <button
        v-for="(_, i) in pages"
        :key="i"
        type="button"
        class="dot"
        :class="{ on: i === pageIndex }"
        :aria-label="`第 ${i + 1} 页`"
        @click="goPage(i)"
      />
    </div>
  </div>
</template>

<style scoped>
.plus-grid-wrap {
  width: 100%;
  background: #f7f7f7;
}

.plus-pages {
  display: flex;
  overflow-x: auto;
  scroll-snap-type: x mandatory;
  -webkit-overflow-scrolling: touch;
  scrollbar-width: none;
}

.plus-pages::-webkit-scrollbar {
  display: none;
}

/* —— phone：微信 4×2（默认固定两排）；adaptive 时 ≤4 一排 —— */
.plus-grid-wrap.phone .plus-page {
  flex: 0 0 100%;
  width: 100%;
  scroll-snap-align: start;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  grid-template-rows: repeat(2, auto);
  row-gap: 18px;
  column-gap: 0;
  padding: 22px 18px 14px;
  box-sizing: border-box;
  justify-items: center;
  align-content: start;
  min-height: 220px;
}

.plus-grid-wrap.phone.adaptive .plus-page {
  min-height: 196px;
  padding: 14px 12px 12px;
}

.plus-grid-wrap.phone.adaptive .plus-page.one-row,
.plus-grid-wrap.phone.adaptive.one-row .plus-page {
  grid-template-rows: auto;
  min-height: 96px;
  padding-bottom: 10px;
}

.plus-grid-wrap.phone .plus-cell {
  width: 100%;
  max-width: 72px;
}

/* —— pc：固定砖居左 · 一排/两排自适应高度 · 超两排翻页 —— */
.plus-grid-wrap.pc {
  background: transparent;
}

.plus-grid-wrap.pc .plus-page {
  flex: 0 0 100%;
  width: 100%;
  scroll-snap-align: start;
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-start;
  align-content: flex-start;
  gap: 14px 16px;
  padding: 12px 14px 10px;
  box-sizing: border-box;
  /* 默认按两排预留；one-row 时压成一排高度 */
  min-height: 196px;
}

.plus-grid-wrap.pc .plus-page.one-row,
.plus-grid-wrap.pc.one-row .plus-page {
  min-height: 96px;
}

.plus-grid-wrap.pc .plus-cell {
  width: 72px;
  flex: none;
}

.plus-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 7px;
  border: none;
  background: transparent;
  padding: 0;
  cursor: pointer;
  min-width: 0;
}

.plus-cell.empty {
  visibility: hidden;
  pointer-events: none;
  cursor: default;
}

.plus-cell:not(.empty):active .ps-ico {
  background-color: #f0f0f0;
}

.plus-cell .ps-ico {
  width: 56px;
  height: 56px;
  border-radius: 8px;
  flex-shrink: 0;
  background-color: #fff;
  background-position: center;
  background-repeat: no-repeat;
  background-size: 26px;
  box-shadow: none;
  border: none;
}

.plus-grid-wrap.phone .plus-cell .ps-ico {
  width: 60px;
  height: 60px;
  background-size: 28px;
}

.plus-cell .ps-ico.cam {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23444444' stroke-width='1.65' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 8h3l2-2h6l2 2h3v11H4V8z'/%3E%3Ccircle cx='12' cy='13' r='3.5'/%3E%3C/svg%3E");
}

.plus-cell .ps-ico.album {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23444444' stroke-width='1.65' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='5' width='18' height='14' rx='2'/%3E%3Ccircle cx='8.5' cy='10' r='1.5'/%3E%3Cpath d='M3 16l5-4 4 3 3-2 6 4'/%3E%3C/svg%3E");
}

.plus-cell .ps-ico.file {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23444444' stroke-width='1.65' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V9l-5-6z'/%3E%3Cpath d='M14 3v6h6'/%3E%3C/svg%3E");
}

.plus-cell .ps-ico.record {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23444444' stroke-width='1.65' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M8 4h8a2 2 0 012 2v14l-3-2-3 2-3-2-3 2V6a2 2 0 012-2z'/%3E%3Cpath d='M9 9h6M9 13h6'/%3E%3C/svg%3E");
}

.plus-cell .ps-ico.call {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23444444' stroke-width='1.65' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M22 16.9v3a2 2 0 01-2.2 2 19.8 19.8 0 01-8.6-3.1 19.5 19.5 0 01-6-6 19.8 19.8 0 01-3.1-8.7A2 2 0 014.1 2h3a2 2 0 012 1.7c.1.9.3 1.8.6 2.6a2 2 0 01-.4 2.1L8.1 9.9a16 16 0 006 6l1.5-1.2a2 2 0 012.1-.4c.8.3 1.7.5 2.6.6a2 2 0 011.7 2z'/%3E%3C/svg%3E");
}

.plus-cell em {
  font-style: normal;
  font-size: 12px;
  line-height: 1.15;
  color: #191919;
  text-align: center;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.plus-dots {
  display: flex;
  justify-content: center;
  gap: 6px;
  padding: 2px 0 8px;
}

.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  border: none;
  padding: 0;
  background: rgba(0, 0, 0, 0.18);
  cursor: pointer;
}

.dot.on {
  background: rgba(0, 0, 0, 0.45);
}
</style>
