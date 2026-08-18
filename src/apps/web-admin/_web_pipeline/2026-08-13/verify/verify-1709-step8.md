# Verify 回合：Step 8 — 联通打磨与验收盘

> **新会话只读审阅**（不改业务码）。  
> 落盘：`_web_pipeline/2026-08-13/verify/verify-1709-step8.md`  
> 口令：`【WebVerify回合】Step 8`

- **plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **step-stop**：`_web_pipeline/2026-08-13/step-stop/step-stop-1652-step8.md`
- **Test 单步**：`_web_pipeline/2026-08-13/test/test-1706-step8-regression.md`（结论：通过）
- **对照 AC**：M-01～M-09 · W-00 · W-06

## 1. 只读输入（Verify Agent 须阅读）

- [x] plan 本 Step 段落（默认 `/city` · 故事线连点 · e2e · `pnpm check` / activate）
- [x] `git diff` 本 Step 改动
- [x] step-stop 十项自检
- [x] WEB 契约：city-home 追踪链 path=`/city` · WEB-00/01 · WEB-REDLINES

## 2. WEB-VERIFY 核对清单

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | plan Step 8 范围 = 本 Step git 改动 | Pass | 见 §2.1 |
| 2 | 追踪链 contracts ↔ registry ↔ i18n ↔ rbac | Pass | `city-home`：`city.home` path=`/city`（index+`home` 双挂）· layout `city` · 无新模块 |
| 3 | `check_boundary_lock.py` 绿 | Pass | `OK: web-admin boundary lock (static)`（2026-08-17 17:09 复跑） |
| 4 | `check_harness.py` 绿 | Pass | `OK: web-admin DevKit harness (...)` |
| 5 | Test 报告与命令可复现 | Pass | 见 §2.2；与 `test-1706` 一致 |
| 6 | 无未授权结构变更 | Pass | 未增删 12 sector；仍三套 layout；**禁止** create:module（本步遵守） |
| 7 | 无 FactoryOS 越权路径 | Pass | 未写 `server/` · `h5-worker` · FactoryOS lock · 模板 |

### 2.1 范围对账（plan vs 工作区）

| 路径 | plan | 实际 | 判定 |
|------|------|------|------|
| 默认路由 | `/` → `/city` | `Navigate to="/city"`；不再指向 `/studio` | Pass |
| city-home | `/city` 即首页 | `index: true` + `path: "home"`；router 双挂 | Pass |
| 故事线 | 壳导航 + 象限可点 | nav：首页/脉搏/资产/工作台/接入；象限 Link → connect/pulse/hub；平台管理 → `/platform/tenants` | Pass |
| e2e | 主路径 | `city-shell.spec.ts` + `shell.spec.ts` 默认 `/city` + `page.route` catalog | Pass |
| M-07 | 关键页 AI 不拆 | 首页 AiCoach；Studio GuideBar；pulse/hub/workbench 仍挂 | Pass |
| M-09 | 无 H5 | 仅 web-admin | Pass |
| W-00 | `pnpm check` · activate | 本回合 `pnpm check` 全绿；完整 `activate.sh`（含 install）留终轮 | Pass |

工作区另有 `docs/` 与 `docs.zip` 删除，**不属于**本 Step；提交时须隔离。`dist/` / `storybook-static` 为 check/build 产物，勿混入功能提交。

### 2.2 测试复现（本回合独立复跑）

```text
$ cd src/apps/web-admin
$ pnpm vitest run src/layout/modules/city/CityShellLayout.step8.test.tsx \
    src/pages/city-home/CityHomePage.step8.test.tsx \
    src/layout/modules/city/CityShellLayout.test.tsx \
    src/pages/city-home/CityHomePage.test.tsx
→ Test Files  4 passed (4) · Tests  8 passed (8)

$ pnpm exec playwright test e2e/step8-city-polish-contracts.spec.ts e2e/city-shell.spec.ts e2e/shell.spec.ts
→ 22 passed (13.6s)

$ pnpm check
→ codegen fresh · tsc · eslint · vitest · build · size:check · e2e 42 passed · storybook:build
→ exit 0

$ bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ bash scripts/py.sh scripts/check_harness.py
→ OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)
```

| 用例 | AC | 结果 |
|------|-----|------|
| T8-00 | W-06 默认 `/city` · city-home index | Pass |
| T8-01 | M-02 城市导航五链（RTL + Playwright 脉搏） | Pass |
| T8-02 | M-01 平台管理 → `/platform/tenants` | Pass |
| T8-03 | M-02 三象限 Link | Pass |
| T8-04 | W-06 `/` 与 `/city*` heading | Pass |
| e2e 哨兵 | W-06 源码三断言 | Pass |
| W-00 | `pnpm check` 全绿 | Pass |

前置：`code.ok` step=8 与 `step-stop-1652-step8.md` 均在。

## 3. 核对项（Pass/Fail）

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | 未超 plan 范围 | Pass | 无新模块/新壳；未改 Studio 六步名序；未改工作台行为 |
| 2 | 写路径 / R-WEB-01–10 | Pass | 首页仍 `useMvpCityCatalog`；不内联「灯塔鞋业」；e2e catalog 走 `page.route` |
| 3 | AC 断言可测 | Pass | 默认路由 / 导航 / 平台落地 / 象限 / 主路径 heading 均有 RTL 或 Playwright |
| 4 | 无重复逻辑迹象 | Pass | index+path 双挂复用同一 lazy；链/假数据仍在 `mvp-city/` |
| 5 | 注释四要素 | Pass | browser-router / city-home registry / CityShellLayout 文件头；harness 绿 |

### step-stop 十项抽查

层界 / 追踪链 / i18n / rbac / MSW / 边界 / 结构 / lint：与 step-stop 一致为 Pass。`prefetch.ts` 修复属 `pnpm check` 转绿必要，未越 WEB-01 锁。完整 `activate.sh` 含 `pnpm install`，工作流规定在 **【WebTest·终轮回归】**，不挡本 Step Verify。

## 4. 结论（必填 · gate 检查）

结论：通过

阻断理由（若有）：无

| 项 | 内容 |
|----|------|
| 结论 | PASS（通过） |
| 风险 | 无 |
| 下一步 | 由你执行 `./scripts/web_gate step --step 8`。本功能末 Step：绿后进入 **【WebTest·终轮回归】** → `./scripts/activate.sh` → `./scripts/web_gate delivery`。本 Agent **不**代发「可以继续」。 |

## 5. 建议（3 条以内）

1. 终轮补完整 `./scripts/activate.sh`（含 install）；提交时隔离 `docs/`、`docs.zip`、`dist/`、`storybook-static`。
2. `e2e/city-shell.spec.ts` 与 `e2e/shell.spec.ts` 各有一份 CITY_CATALOG 夹具，终轮可抽公共 fixture。
3. 既有打磨项仍可择机做：contracts 重复行、create:module 占位 handler、首页 AiCoach `onAdopt` 无跳转、§8.1 状态灯未上屏。
