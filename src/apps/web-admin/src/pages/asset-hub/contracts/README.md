# asset-hub

## 是什么

资产中枢：资产包列表、内容摘要、「复用到新租户」三步 Mock Import。

## 功能

- 列出 catalog.assets（包名/版本/系统/来源租户）
- 「查看摘要」展示包内系统
- 「复用到新租户」：选包 → 差量确认 → 完成
- AiCoach `nodeId=asset-hub`

## 业务含义

M-02 沉淀复用；M-07 模拟 AI；不实现真 Package JSON 下载。

## 用法

路由 `/city/hub`；壳复用 `layout/modules/city`（禁止新建 asset 壳）。

## 追踪链

| 项 | 值 |
|----|-----|
| module-id | `asset-hub` |
| route name | `asset.hub` |
| path | `/city/hub` |
| layout | `city` |
| i18n namespace | `asset-hub` |
| rbac permission | `asset.hub.view` |
| store key | `asset/hub` |
| query hook | `useMvpCityCatalog` |
| api | 复用 `mvp.city.catalog`（city-home）· 本模块无独立业务 fn |

## 上下游

- **上游**：`useMvpCityCatalog` · `AiCoach`
- **下游**：向导本地 state

## 不负责

- 真 Package 文件下载
- 工作台 / 默认路由（后续 Step）

## 验收（AC）

- M-02 · M-07 · M-08 · §8.5

## 变更规则

1. 改 `router/modules/asset-hub/registry.ts` · store · api · i18n · rbac → **同步** 本文件追踪链 + 对应板块 `*/contracts/README.md` 登记索引。
2. `scripts/check_harness.py` 强制追踪链与 registry 一致。

## 开发说明

- 页面入口：`AssetHubPage.lazy.tsx`
- 文案：`i18n/modules/asset-hub/`
- 权限：`rbac/modules/asset/registry.ts` + router `permissions`
- 路由登记：`router/modules/asset-hub/registry.ts`
