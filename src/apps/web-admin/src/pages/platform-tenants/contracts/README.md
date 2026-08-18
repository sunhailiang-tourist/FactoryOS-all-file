# platform-tenants

## 是什么

平台超管租户卡片列表：查看系统数 / Overlay / 影子·开写，并进入租户城市壳。

## 功能

- 列出 `mvp-city` 全部演示租户卡片
- 「进入」写入 mvp-session 并导航 `/city/home`

## 业务含义

M-01 平台管理入口；数据唯一真源 catalog（M-08）。

## 用法

路由 `/platform/tenants`；壳 `layout/modules/platform`。

## 追踪链

| 项 | 值 |
|----|-----|
| module-id | `platform-tenants` |
| route name | `platform.tenants` |
| path | `/platform/tenants` |
| layout | `platform` |
| i18n namespace | `platform-tenants` |
| rbac permission | `platform.tenants.view` |
| store key | `platform/tenants` |
| query hook | `useMvpCityCatalog` |
| api | 复用 `mvp.city.catalog`（city-home）· 本模块无独立 fn |

## 上下游

- **上游**：`useMvpCityCatalog` · `mvp-session`
- **下游**：`/city/home`（CityShellLayout）

## 不负责

- 城市首页四象限（Step 2）
- 默认路由改写（Step 8）

## 验收（AC）

- M-01 · M-08 · §8.2

## 变更规则

1. 改 `router/modules/platform-tenants/registry.ts` · store · api · i18n · rbac → **同步** 本文件追踪链 + 对应板块 `*/contracts/README.md` 登记索引。
2. `scripts/check_harness.py` 强制追踪链与 registry 一致。

## 开发说明

- 页面入口：`PlatformTenantsPage.lazy.tsx`
- 文案：`i18n/modules/platform-tenants/`
- 权限：`rbac/modules/platform/registry.ts` + router `permissions`
- 路由登记：`router/modules/platform-tenants/registry.ts`
