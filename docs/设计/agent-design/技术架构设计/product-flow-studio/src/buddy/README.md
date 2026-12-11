# Ax Buddy（product-flow-studio）

Mock 桌面：版本轨切换 · **各版本代码完全隔离**。

## 结构

| 路径 | 说明 |
|------|------|
| `views/BuddyHome.vue` | `/buddy` 宿主 · 左侧版本切换 |
| `versions/registry.ts` | 版本注册表 |
| `versions/v0/` | **初始版本** — 既有个人/企业分栏 Buddy（原样保留） |
| `versions/v1/` | **第一版** — WorkBuddy 式侧栏 · 助理主场 · 企业工作观测 · SOP · 管理端 |
| `versions/v2/` | **第二版** — v1 底座 + **AI First IM 协同** · 行政档案 · SLA 催办 · PC/手机独立 IM 模块 |
| `versions/v3/` | 占位 · 后续迭代 |

## 门禁

- 版本之间 **禁止互相 import** 组件/store
- 宿主只通过 `registry` 挂载根组件
- 默认打开 **第二版**（`DEFAULT_BUDDY_VERSION = v2`）
- 工作观测设计真源：[工作观测-任务中心-v0.1.md](../../../工作观测-任务中心-v0.1.md)
- v2 IM 体系规划：[versions/v2/PLAN-IM.md](./versions/v2/PLAN-IM.md)
