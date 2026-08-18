# Step 8 单步验收 · WebTest 硬性验收报告

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md` · Step 8
- **对照 test-plan**：`_web_pipeline/2026-08-13/test/test-1636-step8-city-polish.md`
- **对照 step-stop**：`_web_pipeline/2026-08-13/step-stop/step-stop-1652-step8.md`
- **命名**：`test-1706-step8-regression.md`
- **口令**：`【WebTest·Step 8 验收】`
- **日期**：2026-08-17

## 1. git diff 改动面（本 Step）

| 路径 | 变更 | plan 预期落位 | 实际落位 | 结论 |
|------|------|---------------|----------|------|
| `router/browser-router.tsx` | `/` → `/city`；index+path 双挂 | 默认进 `/city` | `Navigate to="/city"`；index+path 同 lazy | PASS |
| `router/modules/city-home/` | `index: true` + `path: "home"` | `/city` 即首页 | `/city` 与 `/city/home` 同页 | PASS |
| `layout/modules/city/CityShellLayout.tsx` | 城市导航 + 平台管理跳转 | 故事线可连点 | nav 首页/脉搏/资产/工作台/接入；平台→`/platform/tenants` | PASS |
| `pages/city-home/CityHomePage.lazy.tsx` | 三象限 Link | 接入/脉搏/资产可点 | `/studio/connect` · `/city/pulse` · `/city/hub` | PASS |
| `e2e/city-shell.spec.ts` · `shell.spec.ts` | W-06 城市场景 + catalog route | Playwright 主路径 | 默认 `/city`；主路径 heading | PASS |
| 新壳 / H5 / create:module | 禁止 | 未做 | 仍三套 layout；无 H5 | PASS |

无越权。无 12 sector 增删。Studio 六步名序未改。

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | 命令 / 证据 | 结果 |
|-------|--------|-------------|------|
| T8-00 / W-06 | 默认 `/city`；city-home index | e2e 源码哨兵 + Playwright `/` | PASS |
| T8-01 / M-02 | 壳导航五链 | RTL + Playwright 脉搏 | PASS |
| T8-02 / M-01 | 平台管理 → `/platform/tenants` | RTL + Playwright | PASS |
| T8-03 / M-02 | 象限 Link | RTL + Playwright | PASS |
| T8-04 / W-06 | 主路径 heading | city-shell 5 条 lazy + `/` | PASS |
| M-07 | 关键页 AI 未拆 | 首页仍 AiCoach；Studio GuideBar | PASS |
| M-09 | 无 H5 | 仅 web-admin | PASS |
| W-00 | `pnpm check` | codegen·tsc·eslint·vitest·build·size·e2e 42·storybook | PASS |
| 验收盘 | boundary / harness | 均 OK | PASS |

### 运行时证据（2026-08-17 17:06 复跑）

```text
$ pnpm vitest run …CityShellLayout.step8 …CityHomePage.step8 …CityShellLayout.test …CityHomePage.test
→ Test Files  4 passed (4)
→ Tests  8 passed (8)

$ pnpm exec playwright test e2e/step8-city-polish-contracts.spec.ts e2e/city-shell.spec.ts e2e/shell.spec.ts
→ 22 passed (12.7s)

$ pnpm check
→ codegen fresh · tsc · eslint · vitest · build · size:check · e2e 42 passed · storybook:build
→ exit 0

$ bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ bash scripts/py.sh scripts/check_harness.py
→ OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)
```

前置：`code.ok`（step=8）与 `step-stop-1652-step8.md` 均在。

本回合未再跑完整 `./scripts/activate.sh`（含 pnpm install）；`pnpm check` 已覆盖 W-00 前端验收盘主体。终轮可补 activate。

## 3. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | pages/layout → catalog · session；禁 functions/RQ | PASS |
| 红线 | R-WEB-01～05、07、09 本步未越权 | PASS |
| 假数据 | 页面无内联「灯塔鞋业」；e2e catalog 为 page.route | PASS |
| 模块治理 | 无新模块；city-home 追踪链 path=`/city`；layout 仍三套 | PASS |

## 4. 已改动代码测试报告（本 Step）

| 用例ID | AC | 步骤 | 结果 |
|--------|-----|------|------|
| T8-00 | W-06 | `Navigate to="/city"` · `index: true` | PASS |
| T8-01 | M-02 | 城市导航五 Link | PASS |
| T8-02 | M-01 | 平台管理落地租户列表 | PASS |
| T8-03 | M-02 | 三象限 href 接入/脉搏/资产 | PASS |
| T8-04 | W-06 | `/` 与 `/city*` heading | PASS |
| e2e 哨兵 | W-06 | 源码三断言 | PASS |

## 5. 架构与代码质量评估（本 Step）

分层 · 落位 · 耦合 · 可维护性：PASS。`index`+`path` 双挂使 `/city` 与 `/city/home` 同页，平台「进入」仍可用。

非阻断备注（不挡 Verify / `web_gate step`）：

- `e2e/city-shell.spec.ts` 与 `e2e/shell.spec.ts` 各有一份 CITY_CATALOG 夹具。
- `rbac/contracts` / `router/contracts` 仍有重复行。harness 仍绿。
- 首页 AiCoach `onAdopt` 仍无跳转。
- create:module 占位 `/v1/ops/pulse` 等仍聚合，业务走 catalog。
- 完整 `activate.sh` 留终轮（本回合 `pnpm check` 已绿）。

## 6. 结论

**结论：通过**

- 进入 **【WebVerify回合】Step 8**（新会话）。
- Verify 通过后：`./scripts/web_gate step --step 8`。
- 本功能末 Step：随后可 **【WebTest·终轮回归】** → `./scripts/activate.sh` → `web_gate delivery`。
- 本 Agent **不**替用户发「可以继续」。
