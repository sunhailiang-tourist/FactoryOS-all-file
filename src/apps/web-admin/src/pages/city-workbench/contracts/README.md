# city-workbench

## 是什么

职能工作台：按当前角色展示主业务链；按钮 / 聊天 / 多模态三模式均可确认执行。

## 功能

- tab：按钮 · 聊天 · 多模态
- 链数据来自 `catalog.chains`（按 mvp-session.role 切片）
- AiCoach `nodeId=workbench`
- 执行结果本地 state（「已执行」）

## 业务含义

M-03/M-04/M-05 同链三入口；聊天为规则/脚本回复，非真 LLM。

## 用法

路由 `/city/workbench`；壳 `layout/modules/city`。

## 追踪链

| 项 | 值 |
|----|-----|
| module-id | `city-workbench` |
| route name | `city.workbench` |
| path | `/city/workbench` |
| layout | `city` |
| i18n namespace | `city-workbench` |
| rbac permission | `city.workbench.view` |
| store key | `city/workbench` |
| query hook | `useMvpCityCatalog` |
| api | 复用 `mvp.city.catalog`（含 chains） |

## 上下游

- **上游**：`useMvpCityCatalog` · `mvp-session` · `AiCoach`
- **下游**：本地执行记录

## 不负责

- 真 LLM / 真语音识别
- 默认路由改写（Step 8）

## 验收（AC）

- M-03 · M-04 · M-05 · M-07 · M-08 · §8.6

## 变更规则

1. 改 router / store / api / i18n / rbac → **同步** 本文件追踪链。
2. 业务链只进 `mocks/mvp-city/chains.ts`。

## 开发说明

- 页面入口：`CityWorkbenchPage.lazy.tsx`
- 权限：`rbac/modules/city/registry.ts`
- 路由：`router/modules/city-workbench/registry.ts`
