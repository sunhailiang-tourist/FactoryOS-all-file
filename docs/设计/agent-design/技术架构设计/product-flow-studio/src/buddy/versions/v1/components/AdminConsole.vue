<script setup lang="ts">
/**
 * 第一版管理端 — 常规治理 + Agent 业务配置（试用后生效）+ 厂商工单内嵌
 */
import { v1Store as s } from '../mock/store'
import type { AdminTab } from '../mock/types'

const tabs: { id: AdminTab; label: string }[] = [
  { id: 'biz-config', label: '业务配置' },
  { id: 'org', label: '组织员工' },
  { id: 'roles', label: '角色权限' },
  { id: 'agents', label: 'Agent / 技能' },
  { id: 'im', label: 'IM 治理' },
  { id: 'vendor', label: '厂商协同' },
]
</script>

<template>
  <div class="admin-mask">
    <div class="admin">
      <header class="admin-bar">
        <div>
          <strong>企业管理</strong>
          <span class="sub">管理员旁路 · 日常壳仍是对话主场</span>
        </div>
        <button type="button" class="close" @click="s.closeAdmin()">返回日常壳</button>
      </header>

      <div class="admin-body">
        <nav class="tabs">
          <button
            v-for="t in tabs"
            :key="t.id"
            type="button"
            :class="{ on: s.adminTab.value === t.id }"
            @click="s.adminTab.value = t.id"
          >
            {{ t.label }}
          </button>
        </nav>

        <main class="panel">
          <template v-if="s.adminTab.value === 'biz-config'">
            <h3>用 Agent 变更业务</h3>
            <p class="lead">
              描述需求 → 推荐功能组合 → 引导配置 → <b>试用通过后才生效</b> → 下发到人/组织节点。
              无合适组合则转厂商工单。
            </p>
            <textarea
              v-model="s.bizDraft.value"
              rows="3"
              placeholder="例如：现有入库单缺批次字段，需要加批次校验并让仓管主管审批"
            />
            <div class="actions">
              <button type="button" class="primary" @click="s.startBizConfig('')">
                让 Agent 推荐组合
              </button>
            </div>

            <ol v-if="s.bizLog.value.length" class="log">
              <li v-for="(line, i) in s.bizLog.value" :key="i">{{ line }}</li>
            </ol>

            <div class="flow">
              <button
                type="button"
                :disabled="s.bizPhase.value !== 'recommend'"
                @click="s.advanceBiz('configure')"
              >
                进入配置
              </button>
              <button
                type="button"
                :disabled="s.bizPhase.value !== 'configure'"
                @click="s.advanceBiz('trial')"
              >
                开始试用
              </button>
              <button
                type="button"
                :disabled="s.bizPhase.value !== 'trial'"
                @click="s.advanceBiz('confirm')"
              >
                试用通过并确认
              </button>
              <button
                type="button"
                class="primary"
                :disabled="s.bizPhase.value !== 'confirm'"
                @click="s.advanceBiz('synced')"
              >
                下发同步
              </button>
              <button type="button" class="ghost" @click="s.advanceBiz('vendor')">
                无组合 · 通知厂商
              </button>
            </div>
            <p class="phase">当前阶段：{{ s.bizPhase.value }}</p>
          </template>

          <template v-else-if="s.adminTab.value === 'vendor'">
            <h3>厂商协同（内嵌）</h3>
            <p class="lead">能力缺口工单状态：已提交 / 开发中 / 已推送。</p>
            <ul v-if="s.vendorTickets.value.length" class="tickets">
              <li v-for="t in s.vendorTickets.value" :key="t.id">
                <strong>{{ t.id }}</strong>
                <span>{{ t.title }}</span>
                <em>{{ t.status }}</em>
              </li>
            </ul>
            <p v-else class="empty">暂无工单。在「业务配置」选择「通知厂商」即可创建。</p>
          </template>

          <template v-else>
            <h3>{{ tabs.find((t) => t.id === s.adminTab.value)?.label }}</h3>
            <p class="lead">Mock 占位：组织 / 角色权限 / Agent 技能 / IM 等常规企业管理能力。</p>
            <ul class="bullets">
              <li>职能包绑定 → 日常壳 SOP 与可调策略</li>
              <li>权限控制 → 谁能进管理端、谁能发布业务变更</li>
              <li>IM 企业通用能力与岗位包正交</li>
            </ul>
          </template>
        </main>
      </div>
    </div>
  </div>
</template>

<style scoped>
.admin-mask {
  position: absolute;
  inset: 0;
  z-index: 30;
  background: rgba(20, 28, 32, 0.35);
  display: flex;
  align-items: stretch;
  justify-content: center;
  padding: 12px;
}

.admin {
  width: min(960px, 100%);
  background: #f7f9f8;
  border-radius: 12px;
  border: 1px solid rgba(55, 75, 80, 0.14);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: 0 20px 50px rgba(20, 40, 50, 0.2);
}

.admin-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  background: #fff;
  border-bottom: 1px solid rgba(55, 75, 80, 0.1);
}

.admin-bar strong {
  color: #1a2228;
  font-size: 15px;
}

.sub {
  margin-left: 10px;
  font-size: 12px;
  color: #5a6670;
}

.close {
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid rgba(55, 75, 80, 0.16);
  background: #fff;
  color: #2f3d48;
  font-size: 12px;
}

.admin-body {
  flex: 1;
  min-height: 0;
  display: flex;
}

.tabs {
  width: 150px;
  flex: none;
  padding: 10px 8px;
  border-right: 1px solid rgba(55, 75, 80, 0.1);
  background: rgba(255, 255, 255, 0.7);
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.tabs button {
  text-align: left;
  padding: 8px 10px;
  border-radius: 8px;
  font-size: 12.5px;
  color: #2f3d48;
}

.tabs button.on {
  background: rgba(45, 154, 127, 0.14);
  font-weight: 650;
}

.panel {
  flex: 1;
  min-width: 0;
  overflow: auto;
  padding: 16px 18px;
}

.panel h3 {
  margin: 0 0 8px;
  color: #1a2228;
  font-size: 16px;
}

.lead {
  margin: 0 0 12px;
  font-size: 13px;
  color: #4a5560;
  line-height: 1.5;
}

textarea {
  width: 100%;
  box-sizing: border-box;
  padding: 10px 12px;
  border-radius: 10px;
  border: 1px solid rgba(55, 75, 80, 0.16);
  background: #fff;
  color: #1a2228;
  font-size: 13px;
  font-family: inherit;
  resize: vertical;
}

.actions {
  margin-top: 8px;
}

.primary {
  padding: 8px 14px;
  border-radius: 8px;
  background: #1a2228;
  color: #fff;
  font-size: 12.5px;
  font-weight: 600;
}

.flow {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}

.flow button {
  padding: 7px 12px;
  border-radius: 8px;
  border: 1px solid rgba(55, 75, 80, 0.16);
  background: #fff;
  color: #2f3d48;
  font-size: 12px;
}

.flow button:disabled {
  opacity: 0.4;
}

.flow .ghost {
  border-color: rgba(226, 85, 85, 0.35);
  color: #b33;
}

.log {
  margin: 12px 0 0;
  padding-left: 18px;
  font-size: 12.5px;
  color: #2f3d48;
  line-height: 1.6;
}

.phase {
  margin-top: 10px;
  font-size: 12px;
  color: #5a6670;
}

.tickets {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.tickets li {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 8px;
  background: #fff;
  border: 1px solid rgba(55, 75, 80, 0.1);
  font-size: 12.5px;
  color: #2f3d48;
}

.tickets em {
  font-style: normal;
  color: #2a7a66;
}

.empty,
.bullets {
  font-size: 13px;
  color: #4a5560;
}

.bullets {
  padding-left: 18px;
  line-height: 1.7;
}
</style>
