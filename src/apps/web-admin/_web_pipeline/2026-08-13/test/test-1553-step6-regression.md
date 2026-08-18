# Step 6 单步验收 · WebTest 硬性验收报告

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md` · Step 6
- **对照 test-plan**：`_web_pipeline/2026-08-13/test/test-1546-step6-asset-hub.md`
- **对照 step-stop**：`_web_pipeline/2026-08-13/step-stop/step-stop-1552-step6.md`
- **命名**：`test-1553-step6-regression.md`
- **口令**：`【WebTest·Step 6 验收】`
- **日期**：2026-08-17

## 1. git diff 改动面（本 Step）

| 路径 | 变更 | plan 预期落位 | 实际落位 | 结论 |
|------|------|---------------|----------|------|
| `pages/asset-hub/**` | 包列表/摘要/复用三步 + RTL/stories | `pages/asset-hub` · create:module | `AssetHubPage.lazy.tsx`（已改名） | PASS |
| `router/modules/asset-hub/` | `asset.hub` · `/city/hub` · layoutId=city | 复用 city 壳 | 同左；无 `layout/modules/asset` | PASS |
| catalog 复用 | 只走 `useMvpCityCatalog` | 禁内联租户名 | 来源租户 `tenants.find` | PASS |
| `mocks/mvp-city/ai-scripts.ts` | `nodeId: "asset-hub"` · 含「复用」 | M-07 | 同左 | PASS |
| workbench / 默认路由 | 后续 Step | 未改 | 未改 | PASS |

无越权。无 12 sector 增删。无 asset 壳。无真 Package 下载。

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | 命令 / 证据 | 结果 |
|-------|--------|-------------|------|
| T6-00 | asset-hub 脚本 + 复用 | vitest + e2e | PASS |
| T6-01 / §8.5 | 包名/版本/系统/来源租户/复用 CTA | RTL `getByText(name)` | PASS |
| T6-02 | 查看摘要 | region「内容摘要」含 pack.systems | PASS |
| T6-03 | 选包 → 差量确认 → 完成 | 目标租户 `tenant-multi-five` name | PASS |
| T6-04 / M-07 | AiCoach nodeId=asset-hub + 采纳 | RTL | PASS |
| M-08 | 不内联「灯塔鞋业」；走 catalog | e2e | PASS |
| 验收盘 | boundary / harness | 均 OK | PASS |

### 运行时证据（2026-08-17 15:53 复跑）

```text
$ pnpm vitest run src/pages/asset-hub src/mocks/mvp-city.step6.test.ts
→ Test Files  2 passed (2)
→ Tests  5 passed (5)

$ pnpm exec playwright test e2e/step6-asset-hub-contracts.spec.ts
→ 3 passed (1.4s)

$ bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ bash scripts/py.sh scripts/check_harness.py
→ OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)
```

前置：`code.ok`（step=6）与 `step-stop-1552-step6.md` 均在。

## 3. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | pages → useMvpCityCatalog；禁 functions/RQ | PASS |
| 红线 | R-WEB-01～05、07、09 本步未越权 | PASS |
| 假数据 | 包/租户来自 catalog；向导本地 state | PASS |
| 模块治理 | router/i18n/rbac/store 已登记；layout 复用 city | PASS |

## 4. 已改动代码测试报告（本 Step）

| 用例ID | AC | 步骤 | 结果 |
|--------|-----|------|------|
| T6-00 | M-07 | nodeId=asset-hub · suggestion 含「复用」 | PASS |
| T6-01 | M-02 · §8.5 | 卡片字段 + 复用 CTA | PASS |
| T6-02 | M-02 | 「查看摘要」→ 内容摘要 | PASS |
| T6-03 | M-02 | 三步向导至「完成」 | PASS |
| T6-04 | M-07 | AiCoach +「采纳」 | PASS |
| e2e T6-00/T6-01/T6-01b | M-08 · W-04 | 源码哨兵 · layoutId=city | PASS |

## 5. 架构与代码质量评估（本 Step）

分层 · 落位 · 耦合 · 可维护性：PASS。来源租户单独节点供 `getByText`，未用正则匹配含 `+` 的租户名。

非阻断备注（不挡 Verify / `web_gate step`）：

- create:module 占位 `/v1/ops/pulse`、`/v1/asset/hub` 已聚合进 handlers，业务仍走 catalog；可后续删占位。
- `rbac/contracts` 表有 `asset` / `platform-tenants` **重复行**。harness 仍绿。
- 差量确认目标租户固定 `tenant-multi-five`（演示约定，与 test-plan 一致）。

## 6. 结论

**结论：通过**

- 进入 **【WebVerify回合】Step 6**（新会话）。
- Verify 通过后：`./scripts/web_gate step --step 6` → 用户 `可以继续` 开 Step 7。
- 本 Agent **不**替用户发「可以继续」。
