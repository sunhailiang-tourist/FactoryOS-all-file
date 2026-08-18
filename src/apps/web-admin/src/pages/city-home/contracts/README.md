# city-home

## 是什么

MVP 城市首页：接入健康 · 运行脉搏 · 资产 · AI 今日四象限。

## 功能

- 按当前租户展示已连系统（钉钉/金蝶等）
- 展示开放卡点 / 待外呼 / 警告数
- 展示资产包与 AI 今日建议（可采纳）

## 业务含义

演示「智能城市」租户侧一页总览；数据唯一真源 `mocks/mvp-city`（经 MSW catalog）。

## 用法

路由 `/city`（index）与 `/city/home` 同页；壳 `layout/modules/city`。

## 追踪链

| 项 | 值 |
|----|-----|
| module-id | `city-home` |
| route name | `city.home` |
| path | `/city` |
| layout | `city` |
| i18n namespace | `city-home` |
| rbac permission | `city.home.view` |
| store key | `city/home` |
| query hook | `useMvpCityCatalog` |
| api | `mvp.city.catalog` · GET `/v1/mvp-city/catalog` |

## 上下游

- **上游**：`useMvpCityCatalog` · `mvp-session` · `AiCoach`
- **下游**：用户采纳建议（后续接 ops-pulse）

## 不负责

- 平台租户列表（Step 3）
- H5 / 真 LLM

## 验收（AC）

- M-01 · M-08 · §8.1 · W-04

## 变更规则

1. 改 `router/modules/city-home/registry.ts` · store · api · i18n · rbac → **同步** 本文件追踪链 + 对应板块 `*/contracts/README.md` 登记索引。
2. `scripts/check_harness.py` 强制追踪链与 registry 一致。

## 开发说明

- 页面入口：`CityHomePage.lazy.tsx`
- 文案：`i18n/modules/city-home/`
- 权限：`rbac/modules/city/registry.ts` + router `permissions`
- 路由登记：`router/modules/city-home/registry.ts`
