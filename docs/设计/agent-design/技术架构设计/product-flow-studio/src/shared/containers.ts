/**
 * 宏观图谱 · 容器父子关系
 * 大框（group）= 容器；框内小块拖大框时必须跟着走
 */
import type { Node } from '@vue-flow/core'

function parsePx(v: unknown): number | undefined {
  if (typeof v === 'number' && Number.isFinite(v)) return v
  if (typeof v === 'string') {
    const n = Number.parseFloat(v)
    return Number.isFinite(n) ? n : undefined
  }
  return undefined
}

function nodeSize(n: Node): { w: number; h: number } {
  const style = (n.style ?? {}) as Record<string, unknown>
  const w =
    parsePx(n.width) ??
    parsePx(style.width) ??
    parsePx(n.dimensions?.width) ??
    118
  const h =
    parsePx(n.height) ??
    parsePx(style.height) ??
    parsePx(n.dimensions?.height) ??
    72
  return { w, h }
}

/** 世界坐标（把相对父节点的 position 累加上去） */
export function absolutePosition(
  n: Node,
  byId: Map<string, Node>,
  seen = new Set<string>(),
): { x: number; y: number } {
  if (seen.has(n.id)) return { ...n.position }
  seen.add(n.id)
  if (!n.parentNode) return { ...n.position }
  const parent = byId.get(n.parentNode)
  if (!parent) return { ...n.position }
  const p = absolutePosition(parent, byId, seen)
  return { x: p.x + n.position.x, y: p.y + n.position.y }
}

/** 父节点必须排在子节点前面（含嵌套 group），否则 Vue Flow 可能丢父子关系 */
export function sortParentsFirst<T extends Node>(nodes: T[]): T[] {
  const byId = new Map(nodes.map((n) => [n.id, n]))
  const depth = (n: T, seen = new Set<string>()): number => {
    if (!n.parentNode) return 0
    if (seen.has(n.id)) return 0
    seen.add(n.id)
    const p = byId.get(n.parentNode)
    return p ? depth(p as T, seen) + 1 : 0
  }
  return [...nodes].sort((a, b) => {
    const da = depth(a)
    const db = depth(b)
    if (da !== db) return da - db
    const ga = a.type === 'group' ? 0 : 1
    const gb = b.type === 'group' ? 0 : 1
    return ga - gb
  })
}

/**
 * 按几何：小块中心落在哪个大框内，就挂到那个容器下（相对坐标）
 * 落在所有大框外 → 解除父子，改为世界坐标
 * 嵌套容器：取面积最小（最内层）的命中框，避免子组被外层抢走
 */
export function reparentByContainment<T extends Node>(nodes: T[]): T[] {
  const byId = new Map(nodes.map((n) => [n.id, n]))
  const groups = nodes.filter((n) => n.type === 'group')

  const next = nodes.map((n) => {
    if (n.type === 'group') {
      // 嵌套 group：同样按几何挂到最内层父 group
      const abs = absolutePosition(n, byId)
      const { w, h } = nodeSize(n)
      const cx = abs.x + w / 2
      const cy = abs.y + h / 2
      let host: T | undefined
      let hostArea = Number.POSITIVE_INFINITY
      for (const g of groups) {
        if (g.id === n.id) continue
        const gp = absolutePosition(g, byId)
        const gs = nodeSize(g)
        if (cx >= gp.x && cx <= gp.x + gs.w && cy >= gp.y && cy <= gp.y + gs.h) {
          const area = gs.w * gs.h
          if (area < hostArea) {
            hostArea = area
            host = g as T
          }
        }
      }
      if (host) {
        const gp = absolutePosition(host, byId)
        return {
          ...n,
          parentNode: host.id,
          extent: 'parent' as const,
          expandParent: false,
          position: { x: abs.x - gp.x, y: abs.y - gp.y },
        }
      }
      if (!n.parentNode) return n
      const { parentNode: _p, extent: _e, ...rest } = n as T & {
        parentNode?: string
        extent?: unknown
      }
      return {
        ...rest,
        parentNode: undefined,
        extent: undefined,
        position: abs,
      } as T
    }

    const abs = absolutePosition(n, byId)
    const { w, h } = nodeSize(n)
    const cx = abs.x + w / 2
    const cy = abs.y + h / 2

    let host: T | undefined
    let hostArea = Number.POSITIVE_INFINITY
    for (const g of groups) {
      const gp = absolutePosition(g, byId)
      const gs = nodeSize(g)
      if (cx >= gp.x && cx <= gp.x + gs.w && cy >= gp.y && cy <= gp.y + gs.h) {
        const area = gs.w * gs.h
        if (area < hostArea) {
          hostArea = area
          host = g as T
        }
      }
    }

    if (host) {
      const gp = absolutePosition(host, byId)
      return {
        ...n,
        parentNode: host.id,
        extent: 'parent' as const,
        expandParent: false,
        position: { x: abs.x - gp.x, y: abs.y - gp.y },
      }
    }

    if (!n.parentNode) return n
    const { parentNode: _p, extent: _e, ...rest } = n as T & {
      parentNode?: string
      extent?: unknown
    }
    return {
      ...rest,
      parentNode: undefined,
      extent: undefined,
      position: abs,
    } as T
  })

  return sortParentsFirst(next)
}

/** 加载后：强制补齐 extent，并纠正「有 parent 但坐标像世界坐标」的脏数据 */
export function normalizeContainers<T extends Node>(nodes: T[]): T[] {
  const byId = new Map(nodes.map((n) => [n.id, n]))

  const fixed = nodes.map((n) => {
    if (!n.parentNode) return n
    const parent = byId.get(n.parentNode)
    if (!parent) {
      const { parentNode: _p, extent: _e, ...rest } = n as T & {
        parentNode?: string
        extent?: unknown
      }
      return { ...rest, parentNode: undefined, extent: undefined } as T
    }
    const ps = nodeSize(parent)
    let pos = { ...n.position }
    // 相对坐标应落在父框附近；若明显超出，当作误存的世界坐标折算
    if (pos.x > ps.w || pos.y > ps.h || pos.x < -80 || pos.y < -80) {
      const gp = absolutePosition(parent, byId)
      pos = { x: pos.x - gp.x, y: pos.y - gp.y }
    }
    return {
      ...n,
      position: pos,
      extent: 'parent' as const,
      expandParent: false,
    }
  })

  return sortParentsFirst(reparentByContainment(fixed))
}
