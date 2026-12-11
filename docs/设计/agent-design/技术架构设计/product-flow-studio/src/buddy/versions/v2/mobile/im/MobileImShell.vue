<script setup lang="ts">
/**
 * 手机 · IM 入口壳 — 列表 / 会话 / 转发 / 通讯录 / 群资料
 */
import { imStore as im } from '../../mock/im'
import MobileImList from './MobileImList.vue'
import MobileImChat from './MobileImChat.vue'
import MobileImForward from './MobileImForward.vue'
import MobileImContacts from './MobileImContacts.vue'
import MobileImGroupSheet from './MobileImGroupSheet.vue'
import MatterCloseSheets from '../../components/im/MatterCloseSheets.vue'
</script>

<template>
  <div class="im-root">
    <MobileImChat v-if="im.mobileImView.value === 'chat'" />
    <MobileImList v-else />
    <MobileImForward v-if="im.forwardOpen.value" />
    <MobileImContacts v-if="im.contactsOpen.value" />
    <MobileImGroupSheet v-if="im.groupPanelOpen.value && im.mobileImView.value === 'chat'" />
    <MatterCloseSheets />
  </div>
</template>

<style scoped>
.im-root {
  height: 100%;
  min-height: 0;
  position: relative;
}
</style>
