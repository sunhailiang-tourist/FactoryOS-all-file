<script setup lang="ts">
/**
 * Buddy 第二版根应用 — PC 完整终端 + 右侧手机阉割面（同源 store 实时同步）
 * 相对 v1：融入 AI First IM 协同 · 行政档案 · SLA
 */
import { ref } from 'vue'
import { v2Store as s } from './mock/store'
import type { AccountKind, JobPack, OrgRole } from './mock/types'
import SideNav from './components/SideNav.vue'
import ChatMain from './components/ChatMain.vue'
import WorkObserve from './components/WorkObserve.vue'
import NavPlaceholder from './components/NavPlaceholder.vue'
import AdminConsole from './components/AdminConsole.vue'
import ImShell from './components/im/ImShell.vue'
import ImAndonOnsiteDialog from './components/im/ImAndonOnsiteDialog.vue'
import MobileShell from './mobile/MobileShell.vue'

const emit = defineEmits<{
  close: []
}>()

const menuOpen = ref(false)

function pickAccount(kind: AccountKind) {
  s.setAccount(kind)
  menuOpen.value = false
}

function pickOrgRole(role: OrgRole) {
  s.setOrgRole(role)
}

function pickJob(pack: JobPack) {
  s.setJob(pack)
}
</script>

<template>
  <div class="v2-stage">
    <div class="v2-window">
      <header class="titlebar">
        <div class="traffic">
          <button type="button" class="dot close" title="返回图谱" @click="emit('close')" />
          <span class="dot dim" />
          <span class="dot dim" />
        </div>
        <div class="brand-block">
          <span class="brand">Ax Buddy</span>
          <span class="sub">第二版 · AI First 沟通协同</span>
        </div>
        <div class="demo">
          <label>
            演示身份
            <select
              :value="s.accountKind.value"
              @change="pickAccount(($event.target as HTMLSelectElement).value as AccountKind)"
            >
              <option value="personal">普通用户</option>
              <option value="enterprise">企业用户</option>
            </select>
          </label>
          <label v-if="s.isEnterprise.value">
            组织角色
            <select
              :value="s.orgRole.value"
              @change="pickOrgRole(($event.target as HTMLSelectElement).value as OrgRole)"
            >
              <option value="employee">普通员工</option>
              <option value="dept_lead">部门负责人</option>
              <option value="executive">高管</option>
              <option value="super_admin">超级管理员</option>
            </select>
          </label>
          <label v-if="s.isEnterprise.value">
            岗位包
            <select
              :value="s.jobPack.value"
              @change="pickJob(($event.target as HTMLSelectElement).value as JobPack)"
            >
              <option value="general">通用</option>
              <option value="admin_oa">行政</option>
              <option value="finance">财务</option>
              <option value="workshop">车间</option>
              <option value="warehouse">仓管</option>
            </select>
          </label>
        </div>
        <div class="user-wrap">
          <button type="button" class="avatar" @click="menuOpen = !menuOpen">
            {{ s.accountLabel.value.slice(0, 1) }}
          </button>
          <div v-if="menuOpen" class="menu">
            <p class="who">
              {{ s.accountLabel.value }}
              <template v-if="s.isEnterprise.value"> · {{ s.orgRoleLabel.value }}</template>
              · {{ s.jobLabel.value }}
            </p>
            <button
              v-if="s.canOpenAdmin.value"
              type="button"
              @click="
                s.openAdmin();
                menuOpen = false
              "
            >
              企业管理
            </button>
            <button type="button" @click="emit('close')">返回图谱</button>
          </div>
        </div>
      </header>

      <div class="body">
        <SideNav />
        <WorkObserve v-if="s.mainPane.value === 'observe'" />
        <ImShell v-else-if="s.mainPane.value === 'im'" />
        <NavPlaceholder v-else-if="s.mainPane.value === 'placeholder'" />
        <ChatMain v-else />
        <AdminConsole v-if="s.adminOpen.value" />
      </div>
    </div>

    <MobileShell />
    <ImAndonOnsiteDialog />
  </div>
</template>

<style scoped>
.v2-stage {
  flex: 1;
  min-height: 0;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: center;
  gap: 32px;
  padding: 8px 20px 8px 16px;
  box-sizing: border-box;
  background: transparent;
  overflow: auto;
}

/* PC 再放大一圈；手机框尺寸不变 */
.v2-window {
  flex: 1 1 auto;
  width: min(1380px, calc(100% - 400px));
  max-width: 1380px;
  height: min(96vh, 980px);
  max-height: 980px;
  min-width: 720px;
  min-height: 0;
  align-self: center;
  display: flex;
  flex-direction: column;
  border-radius: 14px;
  overflow: hidden;
  background: linear-gradient(165deg, #f8faf9 0%, #f0f4f3 55%, #e8eeec 100%);
  border: 1px solid rgba(55, 75, 80, 0.12);
  box-shadow:
    0 0 0 1px rgba(255, 255, 255, 0.7) inset,
    0 22px 56px rgba(40, 60, 70, 0.14);
  color: #1a2228;
}

.titlebar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 12px;
  background: rgba(255, 255, 255, 0.9);
  border-bottom: 1px solid rgba(55, 75, 80, 0.1);
}

.traffic {
  display: flex;
  gap: 6px;
  padding-left: 4px;
}

.dot {
  width: 11px;
  height: 11px;
  border-radius: 50%;
  border: none;
  display: block;
}

.dot.close {
  background: #ff5f57;
  cursor: pointer;
}

.dot.dim {
  background: #febc2e;
  opacity: 0.55;
}

.brand-block {
  display: flex;
  align-items: baseline;
  gap: 8px;
  min-width: 0;
}

.brand {
  font-weight: 700;
  font-size: 14px;
}

.sub {
  font-size: 11px;
  color: #5a6670;
}

.demo {
  margin-left: auto;
  display: flex;
  gap: 10px;
  align-items: center;
  font-size: 11px;
  color: #4a5560;
}

.demo select {
  margin-left: 4px;
  padding: 3px 6px;
  border-radius: 6px;
  border: 1px solid rgba(55, 75, 80, 0.16);
  background: #fff;
  color: #1a2228;
  font-size: 11px;
}

.user-wrap {
  position: relative;
}

.avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: none;
  background: #2d9a7f;
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}

.menu {
  position: absolute;
  right: 0;
  top: calc(100% + 6px);
  width: 180px;
  padding: 6px;
  border-radius: 10px;
  background: #fff;
  border: 1px solid rgba(55, 75, 80, 0.12);
  box-shadow: 0 12px 28px rgba(40, 60, 70, 0.16);
  z-index: 20;
}

.who {
  margin: 0 0 4px;
  padding: 4px 6px;
  font-size: 11px;
  color: #5a6670;
}

.menu button {
  display: block;
  width: 100%;
  text-align: left;
  padding: 8px 10px;
  border: none;
  background: transparent;
  border-radius: 8px;
  font-size: 12.5px;
  color: #1a2228;
  cursor: pointer;
}

.menu button:hover {
  background: rgba(45, 154, 127, 0.12);
}

.body {
  position: relative;
  flex: 1;
  min-height: 0;
  display: flex;
}

@media (max-width: 1280px) {
  .v2-stage {
    flex-wrap: wrap;
    justify-content: center;
    gap: 24px;
  }

  .v2-window {
    width: 100%;
    max-width: 1200px;
    min-width: 0;
    height: min(74vh, 780px);
  }
}
</style>
