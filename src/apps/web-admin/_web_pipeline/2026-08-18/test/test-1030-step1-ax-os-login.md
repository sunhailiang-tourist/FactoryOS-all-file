# test-1030-step1-ax-os-login

- **Step**：1
- **AC**：V-01 · V-02
- **类型**：先红（WebDev 在用户「可以开始」后实现）

## 范围

登录页 1:1 复刻 Make `PageLogin`：`/` → `/login`；桌面左卡右拓扑；`admin` → `/platform/tenants`，其余 → `/city`。

## 用例

| ID | 断言 |
|----|------|
| V-01 | `/login` 可见 Ax OS、智能中枢系统、企业账号/密码/租户 ID、登录；桌面含 HubDiagram |
| V-02 | 提交 `admin` 写 `platform_admin` 并进 `/platform/tenants`；其它账号写 `integrator` 并进 `/city` |
| 哨兵 | 源码含 `HubDiagram`；不含以 `login.html` 为终稿 |

## 落盘

- `src/pages/auth-login/AuthLoginPage.test.tsx`
- `src/layout/modules/auth/AuthShellLayout.test.tsx`
- `e2e/step1-ax-os-login-contracts.spec.ts`
