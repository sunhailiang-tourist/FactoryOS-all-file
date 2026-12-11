/**
 * Buddy 版本注册表 — 只挂已实现版本；占位版不进切换器
 */
import type { Component } from 'vue'
import V0, { versionMeta as meta0 } from './v0'
import V1, { versionMeta as meta1 } from './v1'
import V2, { versionMeta as meta2 } from './v2'

export type BuddyVersionId = 'v0' | 'v1' | 'v2'

export interface BuddyVersionMeta {
  id: BuddyVersionId
  label: string
  summary: string
}

export interface BuddyVersionEntry {
  meta: BuddyVersionMeta
  component: Component
}

export const BUDDY_VERSIONS: BuddyVersionEntry[] = [
  { meta: meta0, component: V0 },
  { meta: meta1, component: V1 },
  { meta: meta2, component: V2 },
]

export const DEFAULT_BUDDY_VERSION: BuddyVersionId = 'v2'

export const BUDDY_VERSION_STORAGE_KEY = 'ax-buddy-ui-version'
