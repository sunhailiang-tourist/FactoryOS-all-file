# step-stop-1617-step7.md

## Step 7 — 职能工作台（按钮 / 聊天 / 多模态）

| 项 | 内容 |
|----|------|
| 状态 | 待 Test 验收 |
| 改动文件 | 见下表 |
| AC | M-03 · M-04 · M-05 · M-07 · M-08 · W-04 |

### 改动文件

| 路径 | 变更 |
|------|------|
| `src/mocks/mvp-city/chains.ts` + types/index | 四职能业务链 · `listChainsForRole` · catalog.chains |
| `src/mocks/mvp-city/ai-scripts.ts` | `nodeId: "workbench"` |
| `src/pages/city-workbench/**` | CityWorkbenchPage 三模式 + AiCoach；RTL/stories |
| `src/router/modules/city-workbench/` | layoutId=`city` · `/city/workbench` |
| `src/rbac/modules/city/` | city.workbench.view |
| `src/mocks/handlers/index.ts` | 聚合 city-workbench 占位 handler |
| `e2e/step7-workbench-contracts.spec.ts` | 源码哨兵（WebTest 先红） |

## 10 项自检

| # | 项 | Pass/Fail |
|---|-----|-----------|
| 1 | 层界 | Pass（useMvpCityCatalog · mvp-session） |
| 2 | 追踪链 | Pass（`/city/workbench`） |
| 3 | i18n | Pass |
| 4 | rbac | Pass |
| 5 | lazy | Pass |
| 6 | MSW | Pass（catalog 含 chains） |
| 7 | 边界无越权 | Pass |
| 8 | 结构无漂移 | Pass（无新壳） |
| 9 | lint/tsc | Pass（vitest 绿） |
| 10 | 无重复逻辑 | Pass（链集中 chains.ts） |

## 运行时证据（必填）

```text
pnpm vitest run src/pages/city-workbench src/mocks/mvp-city.step7.test.ts
→ Test Files  2 passed · Tests  8 passed

pnpm exec playwright test e2e/step7-workbench-contracts.spec.ts
→ 3 passed

bash scripts/py.sh scripts/check_boundary_lock.py → OK
bash scripts/py.sh scripts/check_harness.py → OK
```

## 风险 / 待确认

- 聊天为规则匹配链标题，非真 LLM
- 未改默认路由（Step 8）

## 下一步

→ `【WebTest·Step 7 验收】` → `【WebVerify回合】Step 7` → `./scripts/web_gate step --step 7`
