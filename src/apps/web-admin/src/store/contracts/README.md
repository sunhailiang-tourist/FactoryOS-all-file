# store · 板块契约

## 是什么

状态板块根注册表：`store/registry.ts`（glob 聚合 `store/modules/*` + `store/common/`）。

## 登记索引

| module-id | store key | 说明 |
|-----------|-----------|------|
| `studio-shell` | studio/shell | 侧栏折叠等纯 UI 态（Server State → useStudioFlows） |
| `mvp-session` | mvp/session | MVP 演示会话（端/角色/当前租户）；数据真源 `mocks/mvp-city` |
| `city-home` | city/home | 城市首页局部 UI（AI 采纳标记）；目录走 Query |
| `platform-tenants` | platform/tenants | 平台租户页局部 UI；列表走 useMvpCityCatalog |
| `ops-pulse` | ops/pulse | 运营脉搏局部登记；处理态走页面本地 state |
| `asset-hub` | asset/hub | 资产中枢局部登记；向导态走页面本地 state |
| `city-workbench` | city/workbench | 职能工作台局部登记；执行记录走页面本地 state |
| `auth-login` | auth/login | 登录页局部 UI（最近提交账号）；角色落地走 mvp-session |

跨模块无业务语义状态：`store/common/registry.ts`（**非** modules 子表）。

## 变更规则

1. 新增 `store/modules/{id}/registry.ts` → **同步** 本表 + 对应 `pages/{id}/contracts/README.md`（store key 行）。
2. 业务态禁止散落在 `pages/`；统一在 `store/modules/`。
3. 变更后须 `pnpm check` + harness 绿。
