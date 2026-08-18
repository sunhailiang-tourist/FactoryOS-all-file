# Step 7 单步验收 · WebTest 硬性验收报告

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md` · Step 7
- **对照 test-plan**：`_web_pipeline/2026-08-13/test/test-1604-step7-workbench.md`
- **对照 step-stop**：`_web_pipeline/2026-08-13/step-stop/step-stop-1617-step7.md`
- **命名**：`test-1625-step7-regression.md`
- **口令**：`【WebTest·Step 7 验收】`
- **日期**：2026-08-17

## 1. git diff 改动面（本 Step）

| 路径 | 变更 | plan 预期落位 | 实际落位 | 结论 |
|------|------|---------------|----------|------|
| `pages/city-workbench/**` | 三模式工作台 + RTL/stories | plan 写 `pages/workbench`；create:module 为 `{domain}-{step}` | `CityWorkbenchPage.lazy.tsx`（已改名）；`/city/workbench` | PASS |
| `router/modules/city-workbench/` | `city.workbench` · layoutId=city | 复用 city 壳 | 同左；无第三套壳 | PASS |
| `mocks/mvp-city/chains.ts` | 四职能链 · `listChainsForRole` · catalog.chains | M-03 · M-08 | 同左；handlers 只读目录 | PASS |
| `mocks/mvp-city/ai-scripts.ts` | `nodeId: "workbench"` | M-07 | 同左 | PASS |
| 默认路由 | Step 8 | 未改 | 仍 `Navigate to="/studio"` | PASS |

无越权。无 12 sector 增删。无真 LLM / 真语音识别。聊天为规则匹配链标题。

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | 命令 / 证据 | 结果 |
|-------|--------|-------------|------|
| T7-00 | 四职能链 + workbench 脚本 | vitest + e2e | PASS |
| T7-01 / M-03 / §8.6 | 四职能按钮：步骤条 + 主按钮 → 已执行 | RTL `it.each` 4 角色 | PASS |
| T7-02 / M-04 | 聊天：输入链标题 → 发送 → 确认卡 → 执行 | RTL | PASS |
| T7-03 / M-05 | 多模态：语音/扫码/拍照可见；语音 → 识别结果 → 确认 | RTL | PASS |
| T7-04 / M-07 | AiCoach nodeId=workbench + 采纳 | RTL | PASS |
| M-08 | 不内联「灯塔鞋业」；走 catalog.chains | e2e + 源码 | PASS |
| 验收盘 | boundary / harness | 均 OK | PASS |

### 运行时证据（2026-08-17 16:25 复跑）

```text
$ pnpm vitest run src/pages/city-workbench src/mocks/mvp-city.step7.test.ts
→ Test Files  2 passed (2)
→ Tests  8 passed (8)

$ pnpm exec playwright test e2e/step7-workbench-contracts.spec.ts
→ 3 passed (873ms)

$ bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ bash scripts/py.sh scripts/check_harness.py
→ OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)
```

前置：`code.ok`（step=7）与 `step-stop-1617-step7.md` 均在。

## 3. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | pages → useMvpCityCatalog · mvp-session；禁 functions/RQ | PASS |
| 红线 | R-WEB-01～05、07、09 本步未越权 | PASS |
| 假数据 | 链标题/步骤来自 catalog.chains；执行记录本地 state | PASS |
| 模块治理 | router/i18n/rbac/store 已登记；layout 复用 city | PASS |

## 4. 已改动代码测试报告（本 Step）

| 用例ID | AC | 步骤 | 结果 |
|--------|-----|------|------|
| T7-00 | M-03 · M-07 | 四职能各 ≥1 链 · nodeId=workbench | PASS |
| T7-01 | M-03 · §8.6 | 按钮模式跑通主链 | PASS |
| T7-02 | M-04 | 聊天确认卡后执行 | PASS |
| T7-03 | M-05 | 三入口可见；语音可确认 | PASS |
| T7-04 | M-07 | AiCoach +「采纳」 | PASS |
| e2e T7-00/T7-01/T7-01b | M-08 · W-04 | 源码哨兵 · layoutId=city | PASS |

## 5. 架构与代码质量评估（本 Step）

分层 · 落位 · 耦合 · 可维护性：PASS。`create:module` 产物已改名为 `CityWorkbenchPage`；module-id `city-workbench` 对应 plan 的 workbench。

非阻断备注（不挡 Verify / `web_gate step`）：

- 扫码 / 拍照仅入口可见，无识别结果 Mock（test-plan T7-03 只要求点「语音」）。
- AiCoach 未接 `onAdopt`（「采纳」仍渲染，T7-04 通过）。
- create:module 占位 `/v1/city/workbench` 已聚合，业务仍走 catalog。
- `rbac/contracts` 表仍有 `asset` / `platform-tenants` **重复行**。harness 仍绿。
- 聊天无匹配时回落到当前职能主链（演示约定）。

## 6. 结论

**结论：通过**

- 进入 **【WebVerify回合】Step 7**（新会话）。
- Verify 通过后：`./scripts/web_gate step --step 7` → 用户 `可以继续` 开 Step 8。
- 本 Agent **不**替用户发「可以继续」。
