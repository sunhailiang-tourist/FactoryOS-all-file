# step-stop-1523-step5.md

## Step 5 — 运营脉搏（卡点/通知/外呼/警告）

| 项 | 内容 |
|----|------|
| 状态 | 待 Test 验收 |
| 改动文件 | 见下表 |
| AC | M-02 · M-07 · M-08 · W-04 |

### 改动文件

| 路径 | 变更 |
|------|------|
| `src/pages/ops-pulse/**` | OpsPulsePage 四卡 + 本地处理态 + AiCoach；RTL/stories |
| `src/router/modules/ops-pulse/` | layoutId=`city` · `/city/pulse` |
| `src/rbac/modules/ops/` + `rbac/registry.ts` | ops.pulse.view；四域合并权限 |
| `src/mocks/mvp-city/ai-scripts.ts` | `nodeId: "ops-pulse"` · 「先打给张工…」 |
| `src/mocks/mvp-city.step5.test.ts` | T5-00 |
| `e2e/step5-ops-pulse-contracts.spec.ts` | 源码哨兵（WebTest 先红） |
| `create:module` 脚手架 | store/api/i18n；删除占位 `useOpsPulse`；不建 ops 壳 |

## 10 项自检

| # | 项 | Pass/Fail |
|---|-----|-----------|
| 1 | 层界 | Pass（useMvpCityCatalog；禁 functions/RQ） |
| 2 | 追踪链 | Pass（contracts path `/city/pulse` · layout city） |
| 3 | i18n | Pass（ops-pulse ns） |
| 4 | rbac | Pass（ops 域 + 聚合未丢 city/platform） |
| 5 | lazy | Pass |
| 6 | MSW | Pass（复用 catalog；`/v1/ops/pulse` 占位非真源） |
| 7 | 边界无越权 | Pass |
| 8 | 结构无漂移 | Pass（无 `layout/modules/ops`） |
| 9 | lint/tsc | Pass（vitest 绿） |
| 10 | 无重复逻辑 | Pass（处理态本地 clone，不污染 catalog） |

## 运行时证据（必填）

```text
pnpm vitest run src/pages/ops-pulse src/mocks/mvp-city.step5.test.ts
→ Test Files  2 passed · Tests  5 passed

pnpm exec playwright test e2e/step5-ops-pulse-contracts.spec.ts
→ 3 passed

bash scripts/py.sh scripts/check_boundary_lock.py → OK
bash scripts/py.sh scripts/check_harness.py → OK
```

## 风险 / 待确认

- 外呼仅为任务卡片，无真网关
- 未做 asset-hub / workbench / 默认路由

## 下一步

→ `【WebTest·Step 5 验收】` → `【WebVerify回合】Step 5` → `./scripts/web_gate step --step 5`
