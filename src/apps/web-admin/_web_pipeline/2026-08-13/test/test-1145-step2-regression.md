# Step 2 单步验收 · WebTest 硬性验收报告

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md` · Step 2
- **对照 test-plan**：`_web_pipeline/2026-08-13/test/test-1133-step2-city-home-saas-shell.md`
- **对照 step-stop**：`_web_pipeline/2026-08-13/step-stop/step-stop-1143-step2.md`
- **上次**：`test-1129-step2-regression.md` · 阻断（当时无实现）
- **命名**：`test-1145-step2-regression.md`
- **口令**：`【WebTest·Step 2 验收】`
- **日期**：2026-08-17

## 1. git diff 改动面（本 Step）

| 路径 | 变更 | plan 预期落位 | 实际落位 | 结论 |
|------|------|---------------|----------|------|
| `layout/modules/city/**` | CityShellLayout + registry + RTL | `layout/modules/city` | 同左 · prefix `/city` | PASS |
| `layout/modules/platform/**` | PlatformShellLayout + registry + RTL | `layout/modules/platform` | 同左 · prefix `/platform` | PASS |
| `pages/city-home/**` | CityHomePage 四象限 + test/stories | `pages/city-home` · create:module | `CityHomePage.lazy.tsx`（已改名） | PASS |
| `api/query/hooks/useMvpCityCatalog.ts` | pages 取数入口 | R-WEB-04 query | 同左 | PASS |
| `api/functions/city-home/catalog.fn.ts` | GET `/v1/mvp-city/catalog` | functions 薄封装 | 同左 | PASS |
| `e2e/step2-city-home-contracts.spec.ts` | 源码哨兵 | e2e | 同左 | PASS |
| `pages/platform-tenants` | Step 3 | 本 Step 不做列表 | **未建** | PASS（范围正确） |
| 默认路由 | Step 8 | 仍 `/studio` | 未改 | PASS |
| `scripts/check_harness.py` | rbac 多域合并 | 非 plan 路径；配套 city rbac | 已改 | 备注（未改 12 sector / lock） |

无越权（未写 server / h5-worker / FactoryOS 契约）。无 12 sector 增删。

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | 命令 / 证据 | 结果 |
|-------|--------|-------------|------|
| M-01 | 平台管理 / 当前租户入口可区分 | vitest T2-03 / T2-03b · 端切换写 `surface` | PASS |
| M-01 | 顶栏角色切换 | vitest T2-04 → `business_owner` | PASS |
| M-08 | 数据经 catalog query/MSW；页面不内联租户名 | T2-01/T2-06 · e2e 禁「灯塔鞋业」/functions/RQ | PASS |
| §8.1 | 四象限 + AI 今日采纳 | vitest T2-01 / T2-02 | PASS |
| W-04 | 冒烟 | vitest 8 + playwright 3 + stories 已落盘 | PASS |
| 验收盘 | boundary | `OK: web-admin boundary lock (static)` | PASS |
| 验收盘 | harness | `OK: web-admin DevKit harness (...)` | PASS |

### 运行时证据（2026-08-17 11:44 复跑）

```text
$ pnpm vitest run src/pages/city-home src/layout/modules/city src/layout/modules/platform src/api/query/hooks/useMvpCityCatalog.test.tsx
→ Test Files  4 passed (4)
→ Tests  8 passed (8)

$ pnpm exec playwright test e2e/step2-city-home-contracts.spec.ts
→ 3 passed (1.4s)

$ bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ bash scripts/py.sh scripts/check_harness.py
→ OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)
```

## 3. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | pages → `useMvpCityCatalog` → functions → MSW `mvp-city`；无直引 RQ/functions | PASS |
| 红线 | R-WEB-01～05、07、09 本步未越权 | PASS |
| 假数据 | 首页不内联租户名；catalog 复用 Step1 handler | PASS |
| 模块治理 | create:module 追踪链（router/i18n/rbac/store/api/layout/config）已登记 | PASS |

## 4. 已改动代码测试报告（本 Step）

| 用例ID | AC | 步骤 | 结果 |
|--------|-----|------|------|
| T2-01 | §8.1 · M-08 | 接入健康钉钉/金蝶 · 脉搏卡点/外呼/警告 · 资产包名 | PASS |
| T2-02 | §8.1 | AI 今日脚本 +「采纳」 | PASS |
| T2-03 | M-01 | 「平台管理」「当前租户」aria-pressed + store.surface | PASS |
| T2-03b | M-01 | 平台壳有「平台管理」、无「接入健康」 | PASS |
| T2-04 | M-01 | 角色 combobox → business_owner | PASS |
| T2-05 | layout | `/city` · `/platform` 登记 | PASS |
| T2-06 | M-08 · W-02 | useMvpCityCatalog MSW 双租户 | PASS |
| e2e T2-01/05/06 | W-04 | 源码哨兵 | PASS |

## 5. 架构与代码质量评估（本 Step）

分层 · 落位 · 耦合 · 可维护性：PASS。

非阻断备注（不挡 Verify / `web_gate step`）：

- `handlers/index.ts` 导入了 `cityhomeHandlers` 但未聚合（create:module 占位 `/v1/city/home`）；业务 catalog 走 `mvpCityHandlers`，M-08 不受影响。
- 顶栏「平台管理」只改 `mvp-session.surface`，不跳转 `/platform`（与 plan「默认路由 Step 8」一致）。
- 未跑 `storybook:build`（stories 已在 `CityHomePage.stories.tsx`；全量属 Step 8 / activate）。

## 6. 结论

**结论：通过**

- 进入 **【WebVerify回合】Step 2**（新会话）。
- Verify 通过后：`./scripts/web_gate step --step 2` → 用户 `可以继续` 开 Step 3。
- 本 Agent **不**替用户发「可以继续」。
