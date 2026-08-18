# Verify 回合：Step 7 — 职能工作台（按钮 / 聊天 / 多模态）

> **新会话只读审阅**（不改业务码）。  
> 落盘：`_web_pipeline/2026-08-13/verify/verify-1631-step7.md`  
> 口令：`【WebVerify回合】Step 7`

- **plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **step-stop**：`_web_pipeline/2026-08-13/step-stop/step-stop-1617-step7.md`
- **Test 单步**：`_web_pipeline/2026-08-13/test/test-1625-step7-regression.md`（结论：通过）
- **对照 AC**：M-03 · M-04 · M-05 · M-07 · M-08 · §8.6 · W-04

## 1. 只读输入（Verify Agent 须阅读）

- [x] plan 本 Step 段落（`pages/workbench` · 三模式 · 四职能主链 · 非真 LLM）
- [x] `git diff` 本 Step 改动
- [x] step-stop 十项自检
- [x] WEB 契约：pages/city-workbench/contracts · router/i18n/rbac/store · WEB-00/01 · WEB-REDLINES

## 2. WEB-VERIFY 核对清单

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | plan Step 7 范围 = 本 Step git 改动 | Pass | 见 §2.1 |
| 2 | 追踪链 contracts ↔ registry ↔ i18n ↔ rbac | Pass | `city-workbench`：`city.workbench` `/city/workbench` · layout `city` · i18n ns · `city.workbench.view` · store `city/workbench` · query 复用 `useMvpCityCatalog`（含 chains） |
| 3 | `check_boundary_lock.py` 绿 | Pass | `OK: web-admin boundary lock (static)`（2026-08-17 16:31 复跑） |
| 4 | `check_harness.py` 绿 | Pass | `OK: web-admin DevKit harness (...)` |
| 5 | Test 报告与命令可复现 | Pass | 见 §2.2；与 `test-1625` 一致 |
| 6 | 无未授权结构变更 | Pass | 未增删 12 sector；无第三套壳；create:module 在已有 pages 内 |
| 7 | 无 FactoryOS 越权路径 | Pass | 未写 `server/` · `h5-worker` · FactoryOS lock · 模板 |

### 2.1 范围对账（plan vs 工作区）

| 路径 | plan | 实际 | 判定 |
|------|------|------|------|
| 工作台页 | `pages/workbench` | `pages/city-workbench/CityWorkbenchPage.lazy.tsx`（create:module `{domain}-{step}`；已改名，无 `StudioWorkbenchPage`） | Pass |
| 三模式 | 按钮 / 聊天 / 多模态 | tablist；按钮：步骤条 + `primaryAction` →「已执行」；聊天：输入→气泡→确认卡→执行；多模态：语音/扫码/拍照入口，语音出识别结果并确认 | Pass |
| 四职能链 | 按当前职能主链 | `mocks/mvp-city/chains.ts` · `listChainsForRole` · `catalog.chains`；页按 `mvp-session.role` 切片 | Pass |
| catalog | M-08 | 只走 `useMvpCityCatalog`；不消费 `/v1/city/workbench`；页面无「灯塔鞋业」/写死「你好」 | Pass |
| `ai-scripts` | M-07 | `nodeId: "workbench"` | Pass |
| 默认路由 | Step 8 | 仍 `Navigate to="/studio"` | Pass |
| 真 LLM | 风险：脚本回复 | 聊天按链标题规则匹配，无匹配回落当前职能主链 | Pass |

工作区另有 `docs/` 与 `docs.zip` 删除，**不属于**本 Step；提交时须隔离。

### 2.2 测试复现（本回合独立复跑）

```text
$ cd src/apps/web-admin
$ pnpm vitest run src/pages/city-workbench src/mocks/mvp-city.step7.test.ts
→ Test Files  2 passed (2) · Tests  8 passed (8)

$ pnpm exec playwright test e2e/step7-workbench-contracts.spec.ts
→ 3 passed (1.4s)

$ bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ bash scripts/py.sh scripts/check_harness.py
→ OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)
```

| 用例 | AC | 结果 |
|------|-----|------|
| T7-00 | M-03 · M-07 四职能各 ≥1 链 + nodeId=workbench | Pass |
| T7-01 | M-03 · §8.6 四角色按钮模式跑通主链 | Pass |
| T7-02 | M-04 聊天确认卡后执行 | Pass |
| T7-03 | M-05 三入口可见；语音 → 识别结果 → 确认 | Pass |
| T7-04 | M-07 AiCoach `data-node-id=workbench` +「采纳」 | Pass |
| e2e T7-00/01/01b | M-08 · layoutId=city | Pass |

前置：`code.ok` step=7 与 `step-stop-1617-step7.md` 均在。

## 3. 核对项（Pass/Fail）

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | 未超 plan 范围 | Pass | 未改默认路由；无新壳；无真 LLM / 真语音识别 |
| 2 | 写路径 / R-WEB-01–10 | Pass | lazy 页仅 `useMvpCityCatalog` + mvp-session；链标题来自 catalog.chains |
| 3 | AC 断言可测 | Pass | 四角色按钮 / 聊天 / 多模态语音 / AiCoach 均有 RTL |
| 4 | 无重复逻辑迹象 | Pass | 链集中 `chains.ts`；占位 `/v1/city/workbench` 非业务真源 |
| 5 | 注释四要素 | Pass | 页面/路由/chains 七标签文件头；harness 绿 |

### step-stop 十项抽查

层界 / 追踪链 / i18n / rbac / MSW / 边界 / 结构 / 无重复：与 step-stop 一致为 Pass。聊天规则匹配符合 plan 风险说明。plan 路径 `pages/workbench` 落地为 `city-workbench`，与 create:module 约定一致，Test 已对账。

## 4. 结论（必填 · gate 检查）

结论：通过

阻断理由（若有）：无

| 项 | 内容 |
|----|------|
| 结论 | PASS（通过） |
| 风险 | 无 |
| 下一步 | 由你执行 `./scripts/web_gate step --step 7`；绿后你发送 **`可以继续`** 开 Step 8。本 Agent **不**代发「可以继续」。 |

## 5. 建议（3 条以内）

1. 扫码 / 拍照仅入口可见，无识别结果 Mock（T7-03 只要求语音）。Step 8 打磨可让三入口都出 Mock 识别。
2. create:module 占位 `/v1/city/workbench`（以及既有 ops/asset）已聚合，业务仍走 catalog；Step 8 可删占位。
3. 提交时勿混入 `docs/` 与 `docs.zip`；`rbac/contracts` 的 `asset` / `platform-tenants` 重复行仍在，择机去重。
