/**
 * IM 界面订阅：组件内 computed 才能稳定驱动模板重绘。
 */
import { computed } from 'vue'
import { imStore as im } from './store'

export function useImLive() {
  const liveMessages = computed(() => {
    void im.imUiRev.value
    const conv =
      im.conversations.value.find((c) => c.id === im.activeConvId.value) ?? im.activeConv.value
    return conv ? conv.messages.slice() : []
  })
  const visibleConversations = computed(() => {
    void im.imUiRev.value
    return im.visibleConversations.value
  })
  return { liveMessages, visibleConversations }
}
