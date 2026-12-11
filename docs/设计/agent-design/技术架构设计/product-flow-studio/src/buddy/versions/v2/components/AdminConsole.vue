<script setup lang="ts">
/**
 * 第二版管理端 — 常规治理 + Agent 业务配置 + IM/SLA/行政档案
 */
import { v2Store as s } from '../mock/store'
import { imStore as im } from '../mock/im'
import type { AdminTab } from '../mock/types'
import ImMatterArchive from './ImMatterArchive.vue'

const tabs: { id: AdminTab; label: string }[] = [
  { id: 'biz-config', label: '业务配置' },
  { id: 'org', label: '组织员工' },
  { id: 'roles', label: '角色权限' },
  { id: 'agents', label: 'Agent / 技能' },
  { id: 'im', label: 'IM 治理' },
  { id: 'vendor', label: '厂商协同' },
]

function openAdminTab(id: AdminTab) {
  if (id === 'im' && s.adminTab.value !== 'im') im.closeMatterCase()
  s.adminTab.value = id
}

/** S6 · 从策略卡直达绑定协同群（关管理端，避免「催了却看不见群」） */
function openSlaGroup(matterId: string) {
  const conv = im.findExistingByMatter(matterId)
  if (!conv) {
    im.showToast('该事项还没有协同群')
    return
  }
  im.selectConv(conv.id)
  im.mobileImView.value = 'chat'
  s.setSideNav('im')
  s.closeAdmin()
}
</script>

<template>
  <div class="admin-mask">
    <p v-if="im.toast.value" class="admin-toast">{{ im.toast.value }}</p>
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
            @click="openAdminTab(t.id)"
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

          <template v-else-if="s.adminTab.value === 'im'">
            <h3>IM 治理 · 执行周期 · 事件档案</h3>
            <p class="lead">
              节点 SLA 驱动催办；事件档案以事项为中心，供行政快速检索与奖罚追溯。
            </p>

            <h4 class="subh">执行周期策略</h4>
            <div v-for="p in im.slaPolicies.value" :key="p.id" class="sla-card">
              <div class="sla-top">
                <strong>{{ p.boundMatterTitle }}</strong>
                <label>
                  节点
                  <span class="sla-node">{{ p.nodeLabel }}</span>
                </label>
                <label>
                  周期
                  <input
                    type="number"
                    min="1"
                    max="72"
                    :value="p.cycleHours"
                    @change="
                      im.updateSla(p.id, {
                        cycleHours: Number(($event.target as HTMLInputElement).value) || 2,
                      })
                    "
                  />
                  h
                </label>
                <label class="chk">
                  <input
                    type="checkbox"
                    :checked="p.enabled"
                    @change="
                      im.updateSla(p.id, {
                        enabled: ($event.target as HTMLInputElement).checked,
                      })
                    "
                  />
                  启用
                </label>
              </div>
              <p class="sla-bind">
                事项号 {{ p.boundMatterId }}
                · 责任人 {{ (p.targetNames || []).join('、') || '—' }}
                · {{ im.slaBoundGroupLabel(p.boundMatterId) }}
              </p>
              <p class="sla-meta">
                {{ im.formatSlaLastTick(p.lastTickAt) }}
                · SLA 触达 {{ im.countSlaTouches(p.boundMatterId) }} 条
                · 催办只打绑定事项，不跟当前聊天
              </p>
              <div class="sla-flags">
                <label
                  ><input
                    type="checkbox"
                    :checked="p.autoRemind"
                    @change="
                      im.updateSla(p.id, {
                        autoRemind: ($event.target as HTMLInputElement).checked,
                      })
                    "
                  />自动提醒</label
                >
                <label
                  ><input
                    type="checkbox"
                    :checked="p.autoSuggestGroup"
                    @change="
                      im.updateSla(p.id, {
                        autoSuggestGroup: ($event.target as HTMLInputElement).checked,
                      })
                    "
                  />提示建群</label
                >
                <label
                  ><input
                    type="checkbox"
                    :checked="p.smsUrge"
                    @change="
                      im.updateSla(p.id, {
                        smsUrge: ($event.target as HTMLInputElement).checked,
                      })
                    "
                  />短信催办</label
                >
                <label
                  ><input
                    type="checkbox"
                    :checked="p.voiceUrge"
                    @change="
                      im.updateSla(p.id, {
                        voiceUrge: ($event.target as HTMLInputElement).checked,
                      })
                    "
                  />AI 语音外呼</label
                >
              </div>
              <div class="sla-acts">
                <button type="button" class="primary sm" @click="im.runSlaTick(p.id)">
                  模拟到期催办
                </button>
                <button
                  type="button"
                  class="ghost-sm"
                  :disabled="!im.findExistingByMatter(p.boundMatterId)"
                  @click="openSlaGroup(p.boundMatterId)"
                >
                  打开协同群
                </button>
              </div>
              <p class="sla-hint">
                卡片主标题 = 事项/群名；「{{ p.nodeLabel }}」只是周期节点。催办后可点「打开协同群」看警告挂起。
              </p>
            </div>

            <h4 class="subh">事结解散冷静期</h4>
            <div class="sla-card">
              <div class="sla-top">
                <strong>AI 推动群 · 办结后自动解散</strong>
                <label>
                  冷静期
                  <input
                    type="number"
                    min="1"
                    max="168"
                    :value="im.dissolvePolicy.value.coolDownHours"
                    @change="
                      im.updateDissolvePolicy({
                        coolDownHours:
                          Number(($event.target as HTMLInputElement).value) || 24,
                      })
                    "
                  />
                  h
                </label>
                <label class="chk">
                  <input
                    type="checkbox"
                    :checked="im.dissolvePolicy.value.enabled"
                    @change="
                      im.updateDissolvePolicy({
                        enabled: ($event.target as HTMLInputElement).checked,
                      })
                    "
                  />
                  启用
                </label>
              </div>
              <p class="lead" style="margin-bottom: 10px">
                确认回写后 AI 清算落库并发解散预告；冷静期内有交流则从最后一次重计；到期自动解散。可人工立即解散。档案区分自动/人工。
              </p>
              <p class="lead" style="margin: 0 0 10px">
                模拟冷静期到期请打开下方<strong>该事件详情</strong>再点，只解散这一条，不会误伤其它群。
              </p>
              <p class="lead" style="margin: 14px 0 8px">
                S2 异常卡：未认领超时会升级 @ 上级。转派超时后主持双 @ 并重发异常卡。短信/外呼只在临近或超时触发。现场确认分情况属实 / 带证异常。
                <b>模拟未认领升级 / 转派超时只打当前打开的事件详情</b>，不跟沟通里停在哪个群、也不全库乱找。
              </p>
              <label>
                未认领时效
                <input
                  type="number"
                  min="0.1"
                  step="0.1"
                  max="24"
                  :value="im.andonPolicy.value.claimHours"
                  @change="
                    im.updateAndonPolicy({
                      claimHours: Number(($event.target as HTMLInputElement).value) || 0.5,
                    })
                  "
                />
                h
              </label>
              <label>
                转派接应时效
                <input
                  type="number"
                  min="0.1"
                  step="0.1"
                  max="24"
                  :value="im.andonPolicy.value.reassignHours"
                  @change="
                    im.updateAndonPolicy({
                      reassignHours: Number(($event.target as HTMLInputElement).value) || 0.5,
                    })
                  "
                />
                h
              </label>
              <p class="lead" style="margin: 8px 0 0">
                打开下方一条事件 → 详情里会出现「本事件模拟」，按钮写明线体、问题和节点。
              </p>
              <p v-if="im.toast.value" class="sim-ok">{{ im.toast.value }}</p>
            </div>

            <ImMatterArchive />
          </template>

          <template v-else>
            <h3>{{ tabs.find((t) => t.id === s.adminTab.value)?.label }}</h3>
            <p class="lead">Mock 占位：组织 / 角色权限 / Agent 技能等常规企业管理能力。</p>
            <ul class="bullets">
              <li>职能包绑定 → 日常壳 SOP 与可调策略</li>
              <li>权限控制 → 谁能进管理端、谁能发布业务变更</li>
              <li>IM 与岗位包正交 · 详见「IM 治理」页</li>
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

.admin-toast {
  position: absolute;
  left: 50%;
  top: 18px;
  z-index: 2;
  transform: translateX(-50%);
  margin: 0;
  padding: 8px 14px;
  border-radius: 8px;
  background: #1a5c4c;
  color: #fff;
  font-size: 13px;
  box-shadow: 0 8px 24px rgba(20, 40, 50, 0.22);
}

.sim-ok {
  margin: 8px 0 0;
  font-size: 12px;
  color: #1a5c4c;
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

.subh {
  margin: 18px 0 8px;
  font-size: 13px;
  color: #1a2228;
}

.sla-card {
  margin-bottom: 10px;
  padding: 12px;
  border-radius: 10px;
  background: #fff;
  border: 1px solid rgba(55, 75, 80, 0.1);
}

.sla-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.sla-bind,
.sla-meta,
.sla-hint {
  margin: 0 0 8px;
  font-size: 12px;
  color: #2f3d48;
  line-height: 1.45;
}

.sla-bind .muted,
.sla-meta,
.sla-hint {
  color: #5a6a74;
}

.sla-hint {
  margin-top: 6px;
  margin-bottom: 0;
}

.sla-node {
  margin-left: 4px;
  font-weight: 600;
  color: #1a2228;
}

.sla-acts {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.sla-acts .ghost-sm {
  font-size: 12px;
  padding: 6px 10px;
  border-radius: 8px;
  border: 1px solid rgba(55, 75, 80, 0.18);
  background: #f7f9fa;
  color: #2f3d48;
  cursor: pointer;
}

.sla-acts .ghost-sm:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.sla-top input[type='number'] {
  width: 52px;
  margin: 0 4px;
  padding: 2px 6px;
  border-radius: 6px;
  border: 1px solid rgba(55, 75, 80, 0.16);
}

.sla-flags {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 10px;
  font-size: 12px;
  color: #2f3d48;
}

.sla-flags label,
.chk {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.primary.sm {
  padding: 6px 12px;
  font-size: 12px;
}

.archive {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.archive li {
  padding: 10px 12px;
  border-radius: 8px;
  background: #fff;
  border: 1px solid rgba(55, 75, 80, 0.1);
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.archive li.abn {
  border-color: rgba(196, 92, 38, 0.45);
  background: #fff8f4;
}

.archive li.empty-li {
  color: #888;
  font-size: 13px;
  text-align: center;
}

.archive strong {
  font-size: 12.5px;
  color: #1a5c4c;
}

.archive li.abn strong {
  color: #a03a1a;
}

.archive span {
  font-size: 12.5px;
  color: #1a2228;
}

.archive em {
  font-style: normal;
  font-size: 11px;
  color: #5a6670;
}
</style>
