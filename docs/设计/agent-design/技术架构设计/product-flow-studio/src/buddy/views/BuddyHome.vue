<script setup lang="ts">
/**
 * Buddy 版本宿主 — 清新悬浮版本条 + 居中终端窗
 */
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  BUDDY_VERSIONS,
  BUDDY_VERSION_STORAGE_KEY,
  DEFAULT_BUDDY_VERSION,
  type BuddyVersionId,
} from '../versions/registry'

const router = useRouter()
const versionId = ref<BuddyVersionId>(DEFAULT_BUDDY_VERSION)

onMounted(() => {
  try {
    const saved = localStorage.getItem(BUDDY_VERSION_STORAGE_KEY)
    if (saved === 'v0' || saved === 'v1' || saved === 'v2') {
      versionId.value = saved
    }
  } catch {
    /* ignore */
  }
})

watch(versionId, (id) => {
  try {
    localStorage.setItem(BUDDY_VERSION_STORAGE_KEY, id)
  } catch {
    /* ignore */
  }
})

const current = computed(
  () => BUDDY_VERSIONS.find((v) => v.meta.id === versionId.value) ?? BUDDY_VERSIONS[0]!,
)

function selectVersion(id: BuddyVersionId) {
  versionId.value = id
}

function back() {
  router.push({ name: 'overview' })
}
</script>

<template>
  <div class="host">
    <aside class="version-float" aria-label="Buddy 版本切换">
      <button
        v-for="entry in BUDDY_VERSIONS"
        :key="entry.meta.id"
        type="button"
        class="ver-btn"
        :class="{ on: entry.meta.id === versionId }"
        :title="entry.meta.summary"
        @click="selectVersion(entry.meta.id)"
      >
        {{ entry.meta.label }}
      </button>
    </aside>
    <div class="stage">
      <component :is="current.component" @close="back" />
    </div>
  </div>
</template>

<style scoped>
.host {
  position: relative;
  flex: 1;
  min-height: 0;
  width: 100%;
  height: 100%;
  background:
    radial-gradient(ellipse 70% 50% at 50% 0%, rgba(90, 160, 140, 0.14), transparent 55%),
    #d4ddd9;
}

/* 清新悬浮条：不贴边、不占布局列 */
.version-float {
  position: absolute;
  left: 18px;
  top: 50%;
  transform: translateY(-50%);
  z-index: 40;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 10px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.82);
  border: 1px solid rgba(55, 75, 80, 0.1);
  box-shadow:
    0 8px 28px rgba(40, 60, 70, 0.1),
    0 0 0 1px rgba(255, 255, 255, 0.6) inset;
  backdrop-filter: blur(10px);
}

.ver-btn {
  min-width: 72px;
  padding: 10px 12px;
  border-radius: 10px;
  border: 1px solid transparent;
  background: transparent;
  color: #3d4a54;
  font-size: 13px;
  font-weight: 650;
  text-align: center;
  line-height: 1.25;
}

.ver-btn:hover {
  background: rgba(45, 154, 127, 0.1);
  color: #1f6b58;
}

.ver-btn.on {
  background: rgba(45, 154, 127, 0.16);
  border-color: rgba(45, 154, 127, 0.35);
  color: #1a5c4c;
  box-shadow: 0 1px 0 rgba(255, 255, 255, 0.7) inset;
}

.stage {
  width: 100%;
  height: 100%;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.stage :deep(> *) {
  flex: 1;
  min-height: 0;
  min-width: 0;
}
</style>
