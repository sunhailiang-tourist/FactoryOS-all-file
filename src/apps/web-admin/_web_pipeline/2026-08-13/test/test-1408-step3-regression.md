# Step 3 单步验收 · WebTest 硬性验收报告

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md` · Step 3
- **对照 test-plan**：`_web_pipeline/2026-08-13/test/test-1155-step3-platform-tenants.md`
- **对照 step-stop**：`_web_pipeline/2026-08-13/step-stop/step-stop-1404-step3.md`
- **命名**：`test-1408-step3-regression.md`
- **口令**：`【WebTest·Step 3 验收】`
- **日期**：2026-08-17

## 1. git diff 改动面（本 Step）

| 路径 | 变更 | plan 预期落位 | 实际落位 | 结论 |
|------|------|---------------|----------|------|
| `pages/platform-tenants/**` | 租户卡片 + 进入 + RTL/stories | `pages/platform-tenants` | `PlatformTenantsPage.lazy.tsx` | PASS |
| `router/modules/platform-tenants/` | `platform.tenants` · `/platform/tenants` · layoutId=platform | create:module 追踪链 | 同左 | PASS |
| catalog 复用 | 只走 `useMvpCityCatalog` | 禁新内联 handler | 无新假数据 handler | PASS |
| `src/test/render.tsx` | `renderWithMemoryRouter` | 测试基建（可测 navigate） | 同左 | PASS |
| ops-pulse / 默认路由 | 后续 Step | 未改 | 未改 | PASS |

无越权。无 12 sector 增删。

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | 命令 / 证据 | 结果 |
|-------|--------|-------------|------|
| M-01 | 平台壳租户卡片列表 | vitest T3-01 | PASS |
| §8.2 | 租户名 · 系统数 · Overlay · 影子/开写 · 进入 | T3-01 / T3-02 | PASS |
| M-01 | 进入租户切 city | T3-03：tenantId + surface=tenant + `/city/home` | PASS |
| M-08 | 不内联假数据；走 catalog query | e2e 禁「灯塔鞋业」/functions/RQ；含 useMvpCityCatalog | PASS |
| 验收盘 | RTL | vitest 3 passed | PASS |
| 验收盘 | boundary / harness | 均 OK | PASS |

### 运行时证据（2026-08-17 14:08 复跑）

```text
$ pnpm vitest run src/pages/platform-tenants
→ Test Files  1 passed (1)
→ Tests  3 passed (3)

$ pnpm exec playwright test e2e/step3-platform-tenants-contracts.spec.ts
→ 2 passed (1.3s)

$ bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ bash scripts/py.sh scripts/check_harness.py
→ OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)
```

## 3. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | pages → useMvpCityCatalog；禁 functions/RQ | PASS |
| 红线 | R-WEB-01～05、07、09 本步未越权 | PASS |
| 假数据 | 卡片字段来自 catalog.tenants | PASS |
| 模块治理 | router/i18n/rbac/store/api 已登记 | PASS |

## 4. 已改动代码测试报告（本 Step）

| 用例ID | AC | 步骤 | 结果 |
|--------|-----|------|------|
| T3-01 | M-01 · §8.2 | 灯塔系统数 2 · 华东智造系统数 5 | PASS |
| T3-02 | §8.2 | Overlay 路径标签 · 影子 / 开写 | PASS |
| T3-03 | M-01 | 「进入」写会话并 navigate `/city/home` | PASS |
| e2e T3-01/T3-03 | M-08 · W-04 | 源码哨兵 | PASS |

## 5. 架构与代码质量评估（本 Step）

分层 · 落位 · 耦合 · 可维护性：PASS。

非阻断备注（不挡 Verify / `web_gate step`）：

- `api/i18n/rbac/router` contracts 表有 `platform-tenants` / `platform` **重复行**（create:module 二次追加）。harness 仍绿；建议 Dev 去重，不作为本验收失败。
- `check_harness.py` 对 pages 下 `*.test/stories` 跳过 RQ 层界（测试 Provider 合法）；业务 lazy 页仍禁止。

## 6. 结论

**结论：通过**

- 进入 **【WebVerify回合】Step 3**（新会话）。
- Verify 通过后：`./scripts/web_gate step --step 3` → 用户 `可以继续` 开 Step 4。
- 本 Agent **不**替用户发「可以继续」。
