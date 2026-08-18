# step-stop-1143-step2.md

## Step 2 — SaaS 壳与城市首页

| 项 | 内容 |
|----|------|
| 状态 | 待 Test 验收 |
| 改动文件 | 见下表 |
| AC | M-01 · M-08 · §8.1 · W-04 |

### 改动文件

| 路径 | 变更 |
|------|------|
| `src/layout/modules/city/**` | CityShellLayout + registry + RTL |
| `src/layout/modules/platform/**` | PlatformShellLayout + registry + RTL |
| `src/pages/city-home/**` | CityHomePage 四象限 + stories/test · create:module 追踪链 |
| `src/api/functions/city-home/catalog.fn.ts` | GET `/v1/mvp-city/catalog` |
| `src/api/query/hooks/useMvpCityCatalog.ts` | pages 唯一取数入口 + RTL |
| `src/config/modules/{city,platform}/` | feature flag 子表 |
| `src/rbac/modules/city/` | city.home.view（create:module） |
| `e2e/step2-city-home-contracts.spec.ts` | 源码契约哨兵（先红后绿） |
| `scripts/check_harness.py` | rbac 校验改为多域 `modules/*/registry.ts` |

## 10 项自检

| # | 项 | Pass/Fail |
|---|-----|-----------|
| 1 | 层界 | Pass（pages 仅走 useMvpCityCatalog；禁 functions / RQ） |
| 2 | 追踪链 | Pass（router/layout/api/store/i18n/rbac/config contracts 已同步） |
| 3 | i18n | Pass（city-home zh/en） |
| 4 | rbac | Pass（city.home.view · integrator 可进） |
| 5 | query | Pass（useMvpCityCatalog + MSW） |
| 6 | MSW | Pass（复用 Step1 handlers/mvp-city） |
| 7 | 边界无越权 | Pass（仅 web-admin；无 H5） |
| 8 | 结构无漂移 | Pass（未增 12 sector；layout/pages 已有 sector 内扩展） |
| 9 | lint/tsc | Pass（vitest 收集 + harness 绿） |
| 10 | 无重复逻辑 | Pass（假数据仍仅 mvp-city） |

## 运行时证据（必填）

```text
pnpm vitest run src/pages/city-home src/layout/modules/city src/layout/modules/platform src/api/query/hooks/useMvpCityCatalog.test.tsx
→ Test Files  4 passed (4) · Tests  8 passed (8)

pnpm exec playwright test e2e/step2-city-home-contracts.spec.ts
→ 3 passed

FACTORYOS_ROOT=<repo> bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

FACTORYOS_ROOT=<repo> bash scripts/py.sh scripts/check_harness.py
→ OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)
```

## 风险 / 待确认

- 默认路由仍 `/studio`（Step 8 再切 `/city`）
- `platform-tenants` 列表属 Step 3；本 Step 仅端切换可区分
- CityShellLayout 测试：租户名含 `+`，断言改为 `getByText(name)`（RegExp 量词坑）

## 下一步

→ `【WebTest·Step 2 验收】` → `【WebVerify回合】Step 2` → `./scripts/web_gate step --step 2`
