/**
 * 演示时间锚点 — 以「当天 0 点～此刻」为界，单号日期与任务 updatedAt 对齐
 */
export const DAY_MS = 24 * 60 * 60 * 1000

/** 页面加载时刻，整包 Mock 共用 */
export const DEMO_NOW = Date.now()

export function startOfDemoDay(ts = DEMO_NOW) {
  const d = new Date(ts)
  d.setHours(0, 0, 0, 0)
  return d.getTime()
}

export function atToday(hour: number, minute = 0) {
  const d = new Date(startOfDemoDay())
  d.setHours(hour, minute, 0, 0)
  return d.getTime()
}

/** 相对 DEMO_NOW 回退 */
export function ago(opts: { minutes?: number; hours?: number; days?: number }) {
  const m = (opts.minutes ?? 0) * 60_000
  const h = (opts.hours ?? 0) * 3_600_000
  const d = (opts.days ?? 0) * DAY_MS
  return DEMO_NOW - m - h - d
}

/** 账本引用单号：IN-20260922-008 */
export function docRef(prefix: string, seq: string, ts = DEMO_NOW) {
  const d = new Date(ts)
  const ymd = `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`
  return `${prefix}-${ymd}-${seq}`
}

export function demoDayLabel(ts = DEMO_NOW) {
  const d = new Date(ts)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}
