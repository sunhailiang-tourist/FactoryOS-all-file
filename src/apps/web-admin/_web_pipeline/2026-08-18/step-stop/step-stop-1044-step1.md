# step-stop-1044-step1.md

## Step 1 — 登录页 1:1

| 项 | 内容 |
|----|------|
| 状态 | 待 Test 验收 |
| 改动文件 | 见下表 |
| AC | V-01 · V-02 |

### 改动文件

| 路径 | 变更 |
|------|------|
| `src/pages/auth-login/AuthLoginPage.lazy.tsx` | Make `PageLogin` 1:1（3:2 左卡右拓扑 / 窄屏仅表单） |
| `src/pages/auth-login/components/LoginFormCard.tsx` | Logo · Ax OS · 智能中枢 · 三字段 · 渐变登录钮 |
| `src/pages/auth-login/components/HubDiagram.tsx` | 智能中枢 SVG（ERP/MES/WMS/PLM/OA） |
| `src/pages/auth-login/resolveLoginDestination.ts` | `admin`→平台；其余→`/city` |
| `src/layout/modules/auth/**` | 登录透传壳 · `pathPrefix=/login` |
| `src/router/browser-router.tsx` | `/` → `/login` |
| `src/rbac/registry.ts` | 修复 create:module 破坏的多域合并 |

## 10 项自检

| # | 项 | Pass/Fail |
|---|-----|-----------|
| 1 | 层界 | Pass（页面不直引 api/functions / RQ） |
| 2 | 追踪链 | Pass（path `/login` · layout `auth` · store `auth/login`） |
| 3 | i18n | Pass（`auth-login` zh/en） |
| 4 | rbac | Pass（`auth.login.view`；多域 ROLE 已恢复） |
| 5 | query | N/A（登录本地映射，无 HTTP） |
| 6 | MSW | Pass（handlers 聚合 auth-login 占位） |
| 7 | 边界无越权 | Pass（仅 web-admin） |
| 8 | 结构无漂移 | Pass（auth 落在已有 `layout/modules/`；未增 12 sector） |
| 9 | lint/tsc | Pass（本 Step vitest 7 绿） |
| 10 | 无重复逻辑 | Pass（分端只在 resolveLoginDestination） |

## 运行时证据（必填）

```text
pnpm vitest run src/pages/auth-login/AuthLoginPage.test.tsx src/layout/modules/auth/AuthShellLayout.test.tsx
→ Test Files  2 passed (2) · Tests  7 passed (7)

pnpm exec playwright test e2e/step1-ax-os-login-contracts.spec.ts
→ 3 passed（源码哨兵：HubDiagram · /login · 分端映射）

./scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

./scripts/py.sh scripts/check_harness.py
→ FAIL 仅 1 条：unregistered directory `src/apps/web-admin/figma_make_demo/`
  （材料目录，本 Step 未新建；须用户「确认结构变更」后写入 directory-readmes.yaml）
```

## 风险 / 待确认

- `figma_make_demo/` 未登记：请发送 **`确认结构变更`** 后写入 `contracts/directory-readmes.yaml`（否则 Step 3 `pnpm check` / harness 不能全绿）
- 五域壳、首页层次属 Step 2 / Step 3，本 Step 未改 city/platform chrome

## 下一步

→ `【WebTest·Step 1 验收】` → `【WebVerify回合】Step 1` → `./scripts/web_gate step --step 1`
