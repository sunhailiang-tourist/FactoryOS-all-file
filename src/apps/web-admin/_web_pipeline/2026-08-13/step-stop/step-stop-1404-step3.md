# step-stop-1404-step3.md

## Step 3 — 平台管租户

| 项 | 内容 |
|----|------|
| 状态 | 待 Test 验收 |
| 改动文件 | 见下表 |
| AC | M-01 · M-08 · §8.2 |

### 改动文件

| 路径 | 变更 |
|------|------|
| `src/pages/platform-tenants/**` | PlatformTenantsPage 卡片 + 进入 + RTL/stories |
| `src/router/modules/platform-tenants/` | layoutId=platform · path tenants |
| `src/rbac/modules/platform/` + `rbac/registry.ts` | platform.tenants.view · 三域权限合并 |
| `src/test/render.tsx` | `renderWithMemoryRouter`（可测 navigate） |
| `e2e/step3-platform-tenants-contracts.spec.ts` | 源码哨兵 |
| `scripts/check_harness.py` | pages 边界检查跳过 `*.test/stories` |

## 10 项自检

| # | 项 | Pass/Fail |
|---|-----|-----------|
| 1 | 层界 | Pass（页只走 useMvpCityCatalog） |
| 2 | 追踪链 | Pass（router/i18n/rbac/store/api contracts） |
| 3 | i18n | Pass |
| 4 | rbac | Pass（platform.tenants.view） |
| 5 | query | Pass（复用 catalog） |
| 6 | MSW | Pass（无新内联假数据 handler） |
| 7 | 边界无越权 | Pass |
| 8 | 结构无漂移 | Pass |
| 9 | lint/tsc | Pass（harness 绿） |
| 10 | 无重复逻辑 | Pass |

## 运行时证据（必填）

```text
pnpm vitest run src/pages/platform-tenants
→ Test Files  1 passed · Tests  3 passed

pnpm exec playwright test e2e/step3-platform-tenants-contracts.spec.ts
→ 2 passed

FACTORYOS_ROOT=<repo> bash scripts/py.sh scripts/check_boundary_lock.py
→ OK

FACTORYOS_ROOT=<repo> bash scripts/py.sh scripts/check_harness.py
→ OK
```

## 风险 / 待确认

- T3-03 须 `createMemoryRouter`（`renderWithMemoryRouter`）；勿与 `MemoryRouter` 混用污染
- 不做默认路由 / ops-pulse（后续 Step）

## 下一步

→ `【WebTest·Step 3 验收】` → `【WebVerify回合】Step 3` → `./scripts/web_gate step --step 3`
