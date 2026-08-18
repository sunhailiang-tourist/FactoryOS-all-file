# step-stop-1652-step8.md

## Step 8 — 联通打磨与验收盘

| 项 | 内容 |
|----|------|
| 状态 | 待 Test 验收 |
| 改动文件 | 见下表 |
| AC | M-01～M-09 · W-00 · W-06 |

### 改动文件

| 路径 | 变更 |
|------|------|
| `src/router/browser-router.tsx` | 默认 `/` → `/city`；index+path 双挂 |
| `src/router/modules/city-home/registry.ts` | `index: true` + `path: "home"` |
| `src/layout/modules/city/CityShellLayout.tsx` | 城市导航 · 平台管理→`/platform/tenants` |
| `src/pages/city-home/CityHomePage.lazy.tsx` | 象限 Link→接入/脉搏/资产 |
| `CityShellLayout.step8.test.tsx` · `CityHomePage.step8.test.tsx` | 自 pending-src 复制 |
| `e2e/shell.spec.ts` | catalog page.route（默认 /city） |
| `src/router/prefetch.ts` | 修复损坏源码（pnpm check） |
| rbac city/ops/platform/asset | 去掉未用 VIEW_ROLES 常量 |

## 10 项自检

| # | 项 | Pass/Fail |
|---|-----|-----------|
| 1 | 层界 | Pass |
| 2 | 追踪链 | Pass（city-home path=`/city` · home 别名保留） |
| 3 | i18n | Pass（无新模块） |
| 4 | rbac | Pass |
| 5 | lazy | Pass |
| 6 | MSW | Pass（e2e page.route catalog） |
| 7 | 边界无越权 | Pass |
| 8 | 结构无漂移 | Pass |
| 9 | lint/tsc | Pass（`pnpm check` 全绿） |
| 10 | 无重复逻辑 | Pass |

## 运行时证据（必填）

```text
pnpm vitest run …CityShellLayout.step8 …CityHomePage.step8 …CityShellLayout.test
→ Tests  6 passed

pnpm exec playwright test e2e/step8-city-polish-contracts.spec.ts e2e/city-shell.spec.ts
→ 12 passed

pnpm check
→ codegen · tsc · eslint · vitest · build · size · e2e(42) · storybook:build 全绿

bash scripts/py.sh scripts/check_boundary_lock.py → OK
bash scripts/py.sh scripts/check_harness.py → OK
```

## 风险 / 待确认

- 聊天/工作台行为未改（Step7）
- 无 H5

## 下一步

→ `【WebTest·Step 8 验收】` → `【WebVerify回合】Step 8` → `./scripts/web_gate step --step 8`  
（末 Step：Verify 后可 `【WebTest·终轮回归】` → `web_gate delivery`）
