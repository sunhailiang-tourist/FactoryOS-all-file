# auth-login

## 是什么

Ax OS 登录页：1:1 复刻 Figma Make `PageLogin`（左玻璃登录卡 + 右智能中枢拓扑）。

## 功能

- `/` 重定向到 `/login`
- 桌面 3:2：左 `LoginFormCard`、右 `HubDiagram`；窄屏仅表单
- 提交后写入 `mvp-session` 并按账号分端跳转

## 业务含义

管理端进门仪式；`admin` 进平台治理，其余进制造全景。**禁止**用 `login.html` 居中卡替换。

## 用法

路由 `/login`（auth layout index）；壳 `layout/modules/auth`。

## 追踪链

| 项 | 值 |
|----|-----|
| module-id | `auth-login` |
| route name | `auth.login` |
| path | `/login` |
| layout | `auth` |
| i18n namespace | `auth-login` |
| rbac permission | `auth.login.view` |
| store key | `auth/login` |
| query hook | 无（本地 `resolveLoginDestination`，不接 Server State） |
| api | 无（演示登录不调 HTTP） |

## 上下游

- **上游**：用户输入企业账号 / 密码 / 租户 ID
- **下游**：`mvp-session` · `/city` · `/platform/tenants`

## 不负责

- SSO / 真密码校验
- 五域侧栏（Step 2）

## 验收（AC）

- V-01 · V-02

## 变更规则

1. 改 `router/modules/auth-login/registry.ts` · store · api · i18n · rbac → **同步** 本文件追踪链 + 对应板块 `*/contracts/README.md` 登记索引。
2. `scripts/check_harness.py` 强制追踪链与 registry 一致。

## 开发说明

- 页面入口：`AuthLoginPage.lazy.tsx`
- 文案：`i18n/modules/auth-login/`
- 权限：`rbac/modules/auth/registry.ts` + router `permissions`
- 路由登记：`router/modules/auth-login/registry.ts`
