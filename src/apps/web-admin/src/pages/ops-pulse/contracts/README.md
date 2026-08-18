# ops-pulse

## 是什么

运营脉搏：卡点 / 通知 / 外呼任务 / 警告四卡，Mock 处理态 + AiCoach「先打给谁」。

## 功能

- 四 region 展示 catalog.ops 字段
- 处理 / 记录 / 处置按钮更新页面本地态（不污染共享 catalog）
- AiCoach `nodeId=ops-pulse`

## 业务含义

M-02 卡点协同；M-07 全节点模拟 AI；外呼无真网关。

## 用法

路由 `/city/pulse`；壳复用 `layout/modules/city`（禁止新建 ops 壳）。

## 追踪链

| 项 | 值 |
|----|-----|
| module-id | `ops-pulse` |
| route name | `ops.pulse` |
| path | `/city/pulse` |
| layout | `city` |
| i18n namespace | `ops-pulse` |
| rbac permission | `ops.pulse.view` |
| store key | `ops/pulse` |
| query hook | `useMvpCityCatalog` |
| api | 复用 `mvp.city.catalog`（city-home）· 本模块无独立业务 fn |

## 上下游

- **上游**：`useMvpCityCatalog` · `AiCoach`
- **下游**：页面本地处理态

## 不负责

- 真外呼网关
- 资产中枢 / 工作台 / 默认路由（后续 Step）

## 验收（AC）

- M-02 · M-07 · M-08 · §8.4

## 变更规则

1. 改 `router/modules/ops-pulse/registry.ts` · store · api · i18n · rbac → **同步** 本文件追踪链 + 对应板块 `*/contracts/README.md` 登记索引。
2. `scripts/check_harness.py` 强制追踪链与 registry 一致。

## 开发说明

- 页面入口：`OpsPulsePage.lazy.tsx`
- 文案：`i18n/modules/ops-pulse/`
- 权限：`rbac/modules/ops/registry.ts` + router `permissions`
- 路由登记：`router/modules/ops-pulse/registry.ts`
