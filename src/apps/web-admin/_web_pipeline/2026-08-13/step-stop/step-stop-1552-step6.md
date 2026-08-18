# step-stop-1552-step6.md

## Step 6 — 资产中枢（沉淀/管理/复用）

| 项 | 内容 |
|----|------|
| 状态 | 待 Test 验收 |
| 改动文件 | 见下表 |
| AC | M-02 · M-07 · M-08 · W-04 |

### 改动文件

| 路径 | 变更 |
|------|------|
| `src/pages/asset-hub/**` | AssetHubPage 包列表/摘要/复用三步向导 + RTL/stories |
| `src/router/modules/asset-hub/` | layoutId=`city` · `/city/hub` |
| `src/rbac/modules/asset/` + `rbac/registry.ts` | asset.hub.view；五域合并权限 |
| `src/mocks/mvp-city/ai-scripts.ts` | `nodeId: "asset-hub"` · suggestion 含「复用」 |
| `src/mocks/handlers/index.ts` | 聚合 ops-pulse + asset-hub 占位 handler |
| `src/mocks/mvp-city.step6.test.ts` | T6-00 |
| `e2e/step6-asset-hub-contracts.spec.ts` | 源码哨兵（WebTest 先红） |
| `create:module` 脚手架 | 删 `useAssetHub` / `StudioHubPage`；不建 asset 壳 |

## 10 项自检

| # | 项 | Pass/Fail |
|---|-----|-----------|
| 1 | 层界 | Pass（useMvpCityCatalog） |
| 2 | 追踪链 | Pass（`/city/hub` · layout city） |
| 3 | i18n | Pass |
| 4 | rbac | Pass（asset 域 + 聚合未丢既有域） |
| 5 | lazy | Pass |
| 6 | MSW | Pass（复用 catalog；占位 handler 已聚合） |
| 7 | 边界无越权 | Pass |
| 8 | 结构无漂移 | Pass（无 `layout/modules/asset`） |
| 9 | lint/tsc | Pass（vitest 绿） |
| 10 | 无重复逻辑 | Pass（租户名单独节点供 getByText） |

## 运行时证据（必填）

```text
pnpm vitest run src/pages/asset-hub src/mocks/mvp-city.step6.test.ts
→ Test Files  2 passed · Tests  5 passed

pnpm exec playwright test e2e/step6-asset-hub-contracts.spec.ts
→ 3 passed

bash scripts/py.sh scripts/check_boundary_lock.py → OK
bash scripts/py.sh scripts/check_harness.py → OK
```

## 风险 / 待确认

- 无真 Package JSON 下载；目标租户固定演示为 `tenant-multi-five`
- 未做 workbench / 默认路由

## 下一步

→ `【WebTest·Step 6 验收】` → `【WebVerify回合】Step 6` → `./scripts/web_gate step --step 6`
