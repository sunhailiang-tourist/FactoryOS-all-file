<script setup lang="ts">
/**
 * S5 · 回写预览 / 办结解散确认层（PC + 手机共用）
 * 办结 = 归档 + 解散，不保留只读群
 */
import { imStore as im } from '../../mock/im'
</script>

<template>
  <!-- 回写确认 -->
  <div
    v-if="im.rewritePreview.value"
    class="s5-mask"
    role="dialog"
    aria-modal="true"
    aria-label="回写确认"
    @click.self="im.cancelRewritePreview()"
  >
    <div class="s5-sheet" @click.stop>
      <header class="s5-h">
        <strong>确认回写工作记录</strong>
        <button type="button" class="x" aria-label="关闭" @click="im.cancelRewritePreview()">×</button>
      </header>
      <p class="s5-sub">Buddy AI 已汇总变更预览 · 确认后写入真源</p>
      <div class="s5-matter">
        <em>事项</em>
        <strong>{{ im.rewritePreview.value.matterTitle }}</strong>
      </div>
      <ul class="s5-changes">
        <li v-for="(c, i) in im.rewritePreview.value.changes" :key="i">
          <span class="f">{{ c.field }}</span>
          <span class="from">{{ c.from }}</span>
          <span class="arrow">→</span>
          <span class="to">{{ c.to }}</span>
        </li>
      </ul>
      <label class="s5-lab">结论摘要</label>
      <textarea
        v-model="im.rewritePreview.value.conclusion"
        rows="3"
        class="s5-ta"
        @input="
          im.rewritePreview.value &&
            (im.rewritePreview.value.evidence =
              '协同回写 · ' + im.rewritePreview.value.conclusion.trim())
        "
      />
      <footer class="s5-acts">
        <button type="button" @click="im.cancelRewritePreview()">取消</button>
        <button type="button" class="primary" @click="im.confirmRewrite()">确认回写</button>
      </footer>
    </div>
  </div>

  <!-- 办结解散确认 -->
  <div
    v-else-if="im.closeConfirm.value"
    class="s5-mask"
    role="dialog"
    aria-modal="true"
    aria-label="办结确认"
    @click.self="im.cancelCloseConfirm()"
  >
    <div class="s5-sheet" @click.stop>
      <header class="s5-h">
        <strong>确认立即解散</strong>
        <button type="button" class="x" aria-label="关闭" @click="im.cancelCloseConfirm()">×</button>
      </header>
      <p class="s5-sub">
        {{
          im.closeConfirm.value.willDissolve
            ? '人工解散：跳过冷静期，立即归档并解散本协同通道'
            : '事项办结：单聊保留备查'
        }}
      </p>
      <div class="s5-matter">
        <em>事项</em>
        <strong>{{ im.closeConfirm.value.matterTitle }}</strong>
      </div>
      <label class="s5-lab">办结结论</label>
      <textarea v-model="im.closeConfirm.value.conclusion" rows="3" class="s5-ta" />
      <ul class="s5-bullets">
        <li>档案标记为「人工解散」</li>
        <li>行程 / 事件档案可追溯</li>
        <li v-if="im.closeConfirm.value.willDissolve">协同群立即从列表消失</li>
        <li>若不点立即解散，将按冷静期到期自动解散</li>
      </ul>
      <footer class="s5-acts">
        <button type="button" @click="im.cancelCloseConfirm()">取消</button>
        <button type="button" class="danger" @click="im.confirmCloseAndDissolve()">
          {{ im.closeConfirm.value.willDissolve ? '确认人工解散' : '确认办结' }}
        </button>
      </footer>
    </div>
  </div>
</template>

<style scoped>
.s5-mask {
  position: absolute;
  inset: 0;
  z-index: 40;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  background: rgba(12, 18, 22, 0.45);
  padding: 12px;
}

.s5-sheet {
  width: min(420px, 100%);
  max-height: min(88vh, 560px);
  overflow: auto;
  background: #fff;
  border-radius: 14px 14px 10px 10px;
  box-shadow: 0 16px 40px rgba(20, 30, 40, 0.28);
  padding: 14px 16px 16px;
}

.s5-h {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.s5-h strong {
  font-size: 16px;
  color: #1a2428;
}

.x {
  border: 0;
  background: transparent;
  font-size: 22px;
  line-height: 1;
  color: #6a7880;
  cursor: pointer;
  padding: 0 4px;
}

.s5-sub {
  margin: 6px 0 12px;
  font-size: 12px;
  color: #6a7880;
  line-height: 1.45;
}

.s5-matter {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 10px 12px;
  border-radius: 10px;
  background: #f4f7f8;
  margin-bottom: 12px;
}

.s5-matter em {
  font-style: normal;
  font-size: 11px;
  color: #8a969c;
}

.s5-matter strong {
  font-size: 14px;
  color: #1a2428;
}

.s5-changes {
  list-style: none;
  margin: 0 0 12px;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.s5-changes li {
  display: grid;
  grid-template-columns: 72px 1fr auto 1fr;
  gap: 6px;
  align-items: start;
  font-size: 12px;
  line-height: 1.4;
}

.s5-changes .f {
  color: #6a7880;
  font-weight: 600;
}

.s5-changes .from {
  color: #8a4a20;
  word-break: break-all;
}

.s5-changes .arrow {
  color: #9aa6ac;
}

.s5-changes .to {
  color: #1a6b4a;
  font-weight: 600;
  word-break: break-all;
}

.s5-lab {
  display: block;
  font-size: 11px;
  color: #6a7880;
  margin-bottom: 4px;
}

.s5-ta {
  width: 100%;
  box-sizing: border-box;
  border: 1px solid #d5dde0;
  border-radius: 10px;
  padding: 8px 10px;
  font: inherit;
  font-size: 13px;
  resize: vertical;
  min-height: 64px;
  color: #1a2428;
}

.s5-bullets {
  margin: 12px 0 0;
  padding-left: 18px;
  font-size: 12px;
  color: #3a4a50;
  line-height: 1.55;
}

.s5-acts {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 14px;
}

.s5-acts button {
  border: 1px solid #d0d8dc;
  background: #fff;
  border-radius: 8px;
  padding: 8px 14px;
  font-size: 13px;
  cursor: pointer;
  color: #2a383e;
}

.s5-acts .primary {
  border-color: #1a8f6a;
  background: #1a8f6a;
  color: #fff;
}

.s5-acts .danger {
  border-color: #c45c26;
  background: #c45c26;
  color: #fff;
}

@media (min-width: 720px) {
  .s5-mask {
    align-items: center;
  }
  .s5-sheet {
    border-radius: 14px;
  }
}
</style>
