<script setup lang="ts">
/**
 * 手机 · 我的 — iOS 分组列表；Headline / Body / Footnote
 */
import { v1Store as s } from '../mock/store'
</script>

<template>
  <section class="m-mine">
    <header class="hero">
      <div class="av">{{ s.meName.value.slice(0, 1) }}</div>
      <div class="who">
        <h1>{{ s.meName.value }}</h1>
        <p>
          {{ s.accountLabel.value }}
          <template v-if="s.isEnterprise.value"> · {{ s.orgRoleLabel.value }}</template>
        </p>
        <p class="dept">{{ s.myDept.value }} · {{ s.jobLabel.value }}</p>
      </div>
    </header>

    <div class="group">
      <h2>与 PC 同步</h2>
      <ul>
        <li>
          <span>当前会话</span>
          <strong>{{ s.activeThread.value.title }}</strong>
        </li>
        <li>
          <span>主面板</span>
          <strong>{{ s.mainPane.value }}</strong>
        </li>
        <li>
          <span>记录视野</span>
          <strong>{{ s.canSeeObserve.value ? s.scopeLabel(s.observeScope.value) : '不可见' }}</strong>
        </li>
        <li>
          <span>日期</span>
          <strong>{{ s.dateRangeLabel.value }}</strong>
        </li>
        <li>
          <span>待处理</span>
          <strong>{{ s.blockedCount.value }}</strong>
        </li>
      </ul>
    </div>

    <p class="hint">
      手机是结果面：改演示身份 / 组织角色 / 岗位包请在左侧 PC 顶栏操作，这里会马上跟上。
    </p>
  </section>
</template>

<style scoped>
.m-mine {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 8px 0 20px;
  background: #f2f2f7;
  font-family: inherit;
  color: #000;
}

.hero {
  display: flex;
  gap: 14px;
  align-items: center;
  margin: 8px 16px 16px;
  padding: 14px;
  background: #fff;
  border-radius: 12px;
}

.av {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: #2d9a7f;
  color: #fff;
  display: grid;
  place-items: center;
  font-weight: 600;
  font-size: 22px;
  letter-spacing: -0.4px;
}

.who h1 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -0.45px;
  line-height: 25px;
}

.who p {
  margin: 2px 0 0;
  font-size: 15px;
  line-height: 20px;
  color: rgba(60, 60, 67, 0.6);
}

.dept {
  color: #2d9a7f !important;
  font-size: 13px !important;
  line-height: 18px !important;
}

.group {
  margin: 0 16px;
  background: #fff;
  border-radius: 12px;
  overflow: hidden;
}

.group h2 {
  margin: 0;
  padding: 14px 16px 6px;
  font-size: 13px;
  font-weight: 400;
  line-height: 18px;
  color: rgba(60, 60, 67, 0.6);
  text-transform: none;
}

ul {
  list-style: none;
  margin: 0;
  padding: 0 0 4px;
}

li {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  min-height: 44px;
  padding: 10px 16px;
  border-top: 0.5px solid rgba(60, 60, 67, 0.12);
  font-size: 17px;
  letter-spacing: -0.41px;
  line-height: 22px;
  box-sizing: border-box;
}

li:first-of-type {
  border-top: none;
}

li span {
  color: #000;
  flex-shrink: 0;
}

li strong {
  font-weight: 400;
  color: rgba(60, 60, 67, 0.6);
  text-align: right;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.hint {
  margin: 14px 20px 0;
  font-size: 13px;
  line-height: 18px;
  color: rgba(60, 60, 67, 0.45);
}
</style>
