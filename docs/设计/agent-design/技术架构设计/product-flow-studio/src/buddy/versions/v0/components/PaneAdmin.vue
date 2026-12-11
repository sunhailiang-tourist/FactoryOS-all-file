<script setup lang="ts">
/**
 * 企业管理 — 企业码展示 / 轮换 / 扫码加入
 */
import { buddyStore } from '../mock/warehouse'

const s = buddyStore
</script>

<template>
  <div class="admin">
    <section class="panel">
      <h3>企业邀请码</h3>
      <p class="lead">
        管理员向成员展示企业码（Mock QR）。成员在下方输入码即可「加入」另一家企业。
      </p>

      <div class="qr-box">
        <div class="qr" :class="{ on: s.qrRevealed.value }" @click="s.revealQr()">
          <template v-if="s.qrRevealed.value">
            <div class="qr-grid" aria-hidden="true" />
            <code>{{ s.currentEnterprise.value.inviteCode }}</code>
          </template>
          <span v-else>点击展示企业码</span>
        </div>
        <div class="meta">
          <strong>{{ s.currentEnterprise.value.name }}</strong>
          <p>{{ s.currentEnterprise.value.memberCount }} 名成员 · {{ s.currentEnterprise.value.industry }}</p>
          <button type="button" class="ghost" @click="s.rotateInviteCode()">
            轮换邀请码
          </button>
        </div>
      </div>
    </section>

    <section class="panel">
      <h3>用企业码加入</h3>
      <form class="join" @submit.prevent="s.joinByCode()">
        <input
          v-model="s.joinCodeInput.value"
          placeholder="输入邀请码，如 HS-DEMO-8842"
          maxlength="32"
        />
        <button type="submit">加入</button>
      </form>
      <p class="tip">
        试试已有码
        <button
          type="button"
          class="link"
          @click="s.joinCodeInput.value = 'PT-JOIN-2201'"
        >
          PT-JOIN-2201
        </button>
        切到「伙伴代工联营」
      </p>
    </section>
  </div>
</template>

<style scoped>
.admin {
  padding: 20px 24px;
  overflow: auto;
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.panel {
  padding: 16px 18px;
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(255, 255, 255, 0.03);
}

h3 {
  margin: 0 0 8px;
  font-size: 14px;
}

.lead {
  margin: 0 0 16px;
  font-size: 12px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
  max-width: 48em;
}

.qr-box {
  display: flex;
  gap: 18px;
  align-items: center;
  flex-wrap: wrap;
}

.qr {
  width: 148px;
  height: 148px;
  border-radius: 12px;
  border: 1px dashed rgba(255, 255, 255, 0.2);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  cursor: pointer;
  background: #0a0c10;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
  font-size: 12px;
  transition: border-color 0.2s;
}

.qr.on {
  border-style: solid;
  border-color: rgba(61, 186, 156, 0.5);
}

.qr-grid {
  width: 72px;
  height: 72px;
  background:
    repeating-linear-gradient(
      0deg,
      #e8e6e1 0 4px,
      transparent 4px 8px
    ),
    repeating-linear-gradient(
      90deg,
      #e8e6e1 0 4px,
      transparent 4px 8px
    );
  opacity: 0.85;
  border-radius: 4px;
  animation: pulse 2.4s ease-in-out infinite;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 0.7;
  }
  50% {
    opacity: 1;
  }
}

.qr code {
  font-size: 11px;
  color: #3dba9c;
}

.meta strong {
  display: block;
  margin-bottom: 6px;
}

.meta p {
  margin: 0 0 12px;
  font-size: 12px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
}

.ghost {
  padding: 6px 12px;
  border-radius: 6px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  font-size: 12px;
}

.join {
  display: flex;
  gap: 8px;
  margin-bottom: 10px;
}

.join input {
  flex: 1;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: #12151c;
  color: #e8e6e1;
}

.join button {
  padding: 0 18px;
  border-radius: 8px;
  background: #3dba9c;
  color: #0b0d12;
  font-weight: 600;
}

.tip {
  margin: 0;
  font-size: 12px;
  color: var(--bb-mute, rgba(232, 230, 225, 0.55));
}

.link {
  color: #5b8def;
  text-decoration: underline;
  font-size: 12px;
}
</style>
