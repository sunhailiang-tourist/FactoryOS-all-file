<script setup lang="ts">
/**
 * S2 现场确认层 — Teleport 到 body，避免被聊天栏 / 管理台 / 手机框压住。
 */
import { computed } from 'vue'
import { imStore as im } from '../../mock/im'

const note = computed({
  get: () => im.onsiteNote.value,
  set: (v: string) => {
    im.onsiteNote.value = v
  },
})
const images = computed(() => im.onsiteImages.value ?? [])
const videoOn = computed(() => !!im.onsiteVideoOn.value)
</script>

<template>
  <Teleport to="body">
    <div
      v-if="im.andonOnsiteOpen.value"
      class="mask"
      role="presentation"
      @click.self="im.closeAndonOnsite()"
    >
      <div class="sheet" role="dialog" aria-modal="true" aria-label="现场确认" @click.stop>
        <strong>现场确认</strong>
        <p class="lead">
          <b>情况属实</b>：与异常单对得上，可不传附件。
          <b>确认异常</b>：须图片或视频，并说明情况，跟人责挂钩。
        </p>
        <textarea v-model="note" rows="3" placeholder="可选说明；发现异常时必填现场情况" />
        <div class="media">
          <button type="button" class="chip" @click="im.addOnsiteMockImage()">添加照片</button>
          <button type="button" class="chip" :class="{ on: videoOn }" @click="im.toggleOnsiteVideo()">
            {{ videoOn ? '已附短视频' : '添加短视频' }}
          </button>
        </div>
        <div v-if="images.length || videoOn" class="thumbs">
          <img v-for="(u, i) in images" :key="i" :src="u" alt="现场照片" />
          <span v-if="videoOn" class="vid">视频 00:12</span>
        </div>
        <div class="foot">
          <button type="button" class="ghost" @click="im.closeAndonOnsite()">取消</button>
          <button type="button" class="ok" @click="im.submitAndonOnsite('matched')">情况属实</button>
          <button type="button" class="bad" @click="im.submitAndonOnsite('scene_abnormal')">
            确认异常
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.mask {
  position: fixed;
  inset: 0;
  z-index: 4000;
  background: rgba(16, 22, 28, 0.45);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 16px;
  box-sizing: border-box;
}

.sheet {
  width: min(420px, 100%);
  max-height: min(88vh, 640px);
  overflow: auto;
  padding: 18px 16px 16px;
  border-radius: 14px;
  background: #fff;
  display: flex;
  flex-direction: column;
  gap: 10px;
  box-shadow: 0 24px 64px rgba(10, 18, 24, 0.28);
}

strong {
  font-size: 17px;
  color: #1a2228;
}

.lead {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  color: #5a6670;
}

textarea {
  width: 100%;
  box-sizing: border-box;
  padding: 10px 12px;
  border-radius: 10px;
  border: 1px solid #e4e0db;
  font: inherit;
  font-size: 15px;
  line-height: 1.45;
  resize: vertical;
  min-height: 84px;
}

.media {
  display: flex;
  gap: 8px;
}

.chip {
  flex: 1;
  min-height: 44px;
  border: none;
  border-radius: 10px;
  background: #f4f1ee;
  color: #3d4a54;
  font-weight: 650;
  cursor: pointer;
}

.chip.on {
  background: #e8f6f1;
  color: #1a5c4c;
}

.thumbs {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.thumbs img {
  width: 80px;
  height: 56px;
  object-fit: cover;
  border-radius: 8px;
}

.vid {
  display: grid;
  place-items: center;
  min-width: 96px;
  height: 56px;
  border-radius: 8px;
  background: #1a2228;
  color: #9ad9c4;
  font-size: 12px;
  font-weight: 650;
}

.foot {
  display: flex;
  gap: 8px;
}

.foot button {
  flex: 1;
  min-height: 44px;
  border: none;
  border-radius: 10px;
  font-weight: 650;
  cursor: pointer;
}

.ghost {
  background: #f4f1ee;
  color: #3d4a54;
}

.ok {
  background: #2d9a7f;
  color: #fff;
}

.bad {
  background: #fdecea;
  color: #9b1c1c;
}
</style>
