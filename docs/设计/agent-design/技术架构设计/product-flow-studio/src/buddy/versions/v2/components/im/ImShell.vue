<script setup lang="ts">
/**
 * PC · IM 壳 — 会话列表 + 聊天 + 群资料 / 转发 / 通讯录
 */
import { imStore as im } from '../../mock/im'
import ImSidebar from './ImSidebar.vue'
import ImChat from './ImChat.vue'
import ImGroupPanel from './ImGroupPanel.vue'
import ImForwardModal from './ImForwardModal.vue'
import ImContactsModal from './ImContactsModal.vue'
import MatterCloseSheets from './MatterCloseSheets.vue'
</script>

<template>
  <section class="im-shell">
    <ImSidebar />
    <ImChat />
    <ImGroupPanel v-if="im.groupPanelOpen.value" />
    <ImForwardModal v-if="im.forwardOpen.value" />
    <ImContactsModal v-if="im.contactsOpen.value" />
    <MatterCloseSheets />
    <p v-if="im.lastWarn.value" class="warn-toast" @click="im.lastWarn.value = ''">
      {{ im.lastWarn.value }} · 点按关闭
    </p>
    <p v-if="im.toast.value" class="ok-toast">{{ im.toast.value }}</p>
  </section>
</template>

<style scoped>
.im-shell {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  position: relative;
  background: #fff;
}

.warn-toast {
  position: absolute;
  left: 50%;
  top: 12px;
  transform: translateX(-50%);
  z-index: 5;
  margin: 0;
  padding: 8px 14px;
  border-radius: 8px;
  background: #fff6e8;
  border: 1px solid rgba(196, 92, 38, 0.35);
  color: #8a3a12;
  font-size: 12px;
  cursor: pointer;
  box-shadow: 0 8px 20px rgba(40, 60, 70, 0.12);
}

.ok-toast {
  position: absolute;
  left: 50%;
  bottom: 16px;
  transform: translateX(-50%);
  z-index: 5000;
  margin: 0;
  padding: 8px 16px;
  border-radius: 8px;
  background: rgba(20, 28, 32, 0.82);
  color: #fff;
  font-size: 12px;
  pointer-events: none;
}
</style>
