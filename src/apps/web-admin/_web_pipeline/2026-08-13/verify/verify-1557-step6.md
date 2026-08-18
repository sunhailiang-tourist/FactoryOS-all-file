# Verify 回合：Step 6 — 资产中枢（沉淀/管理/复用）

> **新会话只读审阅**（不改业务码）。  
> 落盘：`_web_pipeline/2026-08-13/verify/verify-1557-step6.md`  
> 口令：`【WebVerify回合】Step 6`

- **plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **step-stop**：`_web_pipeline/2026-08-13/step-stop/step-stop-1552-step6.md`
- **Test 单步**：`_web_pipeline/2026-08-13/test/test-1553-step6-regression.md`（结论：通过）
- **对照 AC**：M-02 · M-07 · M-08 · §8.5 · W-04

## 1. 只读输入（Verify Agent 须阅读）

- [x] plan 本 Step 段落（`pages/asset-hub` · 包列表 · 摘要 · 复用三步）
- [x] `git diff` 本 Step 改动
- [x] step-stop 十项自检
- [x] WEB 契约：pages/asset-hub/contracts · router/i18n/rbac/store · WEB-00/01 · WEB-REDLINES

## 2. WEB-VERIFY 核对清单

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | plan Step 6 范围 = 本 Step git 改动 | Pass | 见 §2.1 |
| 2 | 追踪链 contracts ↔ registry ↔ i18n ↔ rbac | Pass | `asset-hub`：`asset.hub` `/city/hub` · layout `city` · i18n ns · `asset.hub.view` · store `asset/hub` · query 复用 `useMvpCityCatalog` |
| 3 | `check_boundary_lock.py` 绿 | Pass | `OK: web-admin boundary lock (static)`（2026-08-17 15:57 复跑） |
| 4 | `check_harness.py` 绿 | Pass | `OK: web-admin DevKit harness (...)` |
| 5 | Test 报告与命令可复现 | Pass | 见 §2.2；与 `test-1553` 一致 |
| 6 | 无未授权结构变更 | Pass | 未增删 12 sector；无 `layout/modules/asset`；create:module 在已有 pages 内 |
| 7 | 无 FactoryOS 越权路径 | Pass | 未写 `server/` · `h5-worker` · FactoryOS lock · 模板 |

### 2.1 范围对账（plan vs 工作区）

| 路径 | plan | 实际 | 判定 |
|------|------|------|------|
| `pages/asset-hub` | 包列表 + 摘要 + 复用三步 + AI | `AssetHubPage.lazy.tsx`：article 卡片（包名/版本/含系统/来源租户/复用 CTA）+ 内容摘要 + 选包→差量确认→完成 + AiCoach | Pass |
| router | create:module · 复用 city 壳 | `layoutId=city` · path `hub` → `/city/hub`；lazy 指向 `AssetHubPage`（无 `StudioHubPage`） | Pass |
| catalog | M-08 复用 | 只走 `useMvpCityCatalog`；不消费 `/v1/asset/hub`；来源租户 `tenants.find`；页面无「灯塔鞋业」字面量 | Pass |
| `ai-scripts` | 复用节点 | `nodeId: "asset-hub"` · suggestion 含「复用」 | Pass |
| workbench | Step 7 | **未建** `pages/workbench` | Pass |
| 默认路由 | Step 8 | 仍 `Navigate to="/studio"` | Pass |
| 真 Package 下载 | 风险：可不做 | 未实现下载；差量目标租户固定 `tenant-multi-five`（与 test-plan 一致） | Pass |

工作区另有 `docs/` 与 `docs.zip` 删除，**不属于**本 Step；提交时须隔离。

### 2.2 测试复现（本回合独立复跑）

```text
$ cd src/apps/web-admin
$ pnpm vitest run src/pages/asset-hub src/mocks/mvp-city.step6.test.ts
→ Test Files  2 passed (2) · Tests  5 passed (5)

$ pnpm exec playwright test e2e/step6-asset-hub-contracts.spec.ts
→ 3 passed (1.8s)

$ bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ bash scripts/py.sh scripts/check_harness.py
→ OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)
```

| 用例 | AC | 结果 |
|------|-----|------|
| T6-00 | M-07 asset-hub 脚本 + suggestion 含「复用」 | Pass |
| T6-01 | M-02 · §8.5 包名/版本/系统/来源租户/复用 CTA | Pass |
| T6-02 | 「查看摘要」→ 内容摘要含 pack.systems | Pass |
| T6-03 | 选包 → 差量确认（目标租户名）→ 完成 | Pass |
| T6-04 | M-07 AiCoach `data-node-id=asset-hub` +「采纳」 | Pass |
| e2e T6-00/01/01b | M-08 · layoutId=city · 禁 functions/RQ | Pass |

前置：`code.ok` step=6 与 `step-stop-1552-step6.md` 均在。

## 3. 核对项（Pass/Fail）

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | 未超 plan 范围 | Pass | 无 workbench；未改默认路由；无 asset 壳；无真 Package 下载 |
| 2 | 写路径 / R-WEB-01–10 | Pass | lazy 页仅 `useMvpCityCatalog`；来源租户走 catalog；向导本地 state |
| 3 | AC 断言可测 | Pass | 卡片字段 / 摘要 / 三步向导 / AiCoach 均有 RTL |
| 4 | 无重复逻辑迹象 | Pass | 复用 catalog；占位 `/v1/asset/hub` 非业务真源 |
| 5 | 注释四要素 | Pass | 页面/路由/rbac 七标签文件头；harness 绿 |

### step-stop 十项抽查

层界 / 追踪链 / i18n / rbac / MSW / 边界 / 结构 / 无重复：与 step-stop 一致为 Pass。无真 Package 下载符合 plan 风险说明。目标租户用 id 查找 name，未用正则匹配含 `+` 的租户名。

## 4. 结论（必填 · gate 检查）

结论：通过

阻断理由（若有）：无

| 项 | 内容 |
|----|------|
| 结论 | PASS（通过） |
| 风险 | 无 |
| 下一步 | 由你执行 `./scripts/web_gate step --step 6`；绿后你发送 **`可以继续`** 开 Step 7。本 Agent **不**代发「可以继续」。 |

## 5. 建议（3 条以内）

1. create:module 占位 `/v1/ops/pulse`、`/v1/asset/hub` 已聚合进 handlers，业务仍走 catalog；Step 8 可删占位，勿当假数据真源。
2. `rbac/contracts` 表有 `asset` / `platform-tenants` **重复行**。harness 仍绿，择机去重。
3. 提交时勿混入 `docs/` 与 `docs.zip`。
