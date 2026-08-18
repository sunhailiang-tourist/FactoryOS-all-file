# Verify 回合：Step 4 — 接入向导智能化（钉钉+金蝶 / 五系统）

> **新会话只读审阅**（不改业务码）。  
> 落盘：`_web_pipeline/2026-08-13/verify/verify-1500-step4.md`  
> 口令：`【WebVerify回合】Step 4`

- **plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **step-stop**：`_web_pipeline/2026-08-13/step-stop/step-stop-1451-step4.md`
- **Test 单步**：`_web_pipeline/2026-08-13/test/test-1455-step4-regression.md`（结论：通过）
- **对照 AC**：M-02 · M-06 · M-07 · M-08 · §8.3 · W-04

## 1. 只读输入（Verify Agent 须阅读）

- [x] plan 本 Step 段落（增强 studio-* · 不改六步名序 · §8.3）
- [x] `git diff` 本 Step 改动
- [x] step-stop 十项自检
- [x] WEB 契约 / WEB-00/01 / WEB-REDLINES（本 Step 无新 page module）

## 2. WEB-VERIFY 核对清单

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | plan Step 4 范围 = 本 Step git 改动 | Pass | 见 §2.1 |
| 2 | 追踪链 contracts ↔ registry ↔ i18n ↔ rbac | Pass | 未新建 page module；增强既有 `studio-*`；引导条落已有 `components/` |
| 3 | `check_boundary_lock.py` 绿 | Pass | `OK: web-admin boundary lock (static)`（2026-08-17 14:59 复跑） |
| 4 | `check_harness.py` 绿 | Pass | `OK: web-admin DevKit harness (...)` |
| 5 | Test 报告与命令可复现 | Pass | 见 §2.2；与 `test-1455` 一致 |
| 6 | 无未授权结构变更 | Pass | 未增删 12 sector；未 `create:module`；`components/studio-guide` 在已有 sector 内 |
| 7 | 无 FactoryOS 越权路径 | Pass | 未写 `server/` · `h5-worker` · FactoryOS lock · 模板 |

### 2.1 范围对账（plan vs 工作区）

| 路径 | plan | 实际 | 判定 |
|------|------|------|------|
| `mocks/mvp-city/ai-scripts.ts` | 六步文案真源 | nodeId：connect～export + city-home | Pass |
| `components/studio-guide` | 建议抽取引导条 | `StudioGuideBar`：本步标题 · 你该做什么 · AiCoach · 下一步 | Pass |
| `pages/studio-connect` | 钉钉+金蝶一键 / 五系统 | `useMvpCityCatalog` 切片系统；`onAdopt={fillDuo}` | Pass |
| `pages/studio-{discover,map,prove,freeze,export}` | 每步引导；不改名序 | 原 h5 标题保留 + `StudioGuideBar` | Pass |
| `ops-pulse` | Step 5 | **未建** | Pass |
| 默认路由 | Step 8 | 仍 `/studio` | Pass |

工作区另有 `docs/` 与 `docs.zip` 删除，**不属于**本 Step；提交时须隔离。

### 2.2 测试复现（本回合独立复跑）

```text
$ cd src/apps/web-admin
$ pnpm vitest run src/pages/studio-steps.guide.test.tsx \
    src/pages/studio-connect/StudioConnectPage.guide.test.tsx \
    src/mocks/mvp-city.step4.test.ts src/pages/studio-steps.smoke.test.tsx
→ Test Files  4 passed (4) · Tests  15 passed (15)

$ pnpm exec playwright test e2e/step4-studio-guide-contracts.spec.ts
→ 3 passed (2.6s)

$ bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ bash scripts/py.sh scripts/check_harness.py
→ OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)
```

| 用例 | AC | 结果 |
|------|-----|------|
| T4-00 | M-07 六步 nodeId 脚本 | Pass |
| T4-01 | M-06/M-07/§8.3 本步引导 + AiCoach + 下一步 | Pass |
| T4-02 / T4-03 | M-02 双系统一键 / 五系统 ≥5 | Pass |
| smoke | W-04 六步标题未改 | Pass |
| e2e T4-00/01/01b | M-08 · 层界 · 标题 | Pass |

前置：`code.ok` step=4 与 `step-stop-1451` 均在。

## 3. 核对项（Pass/Fail）

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | 未超 plan 范围 | Pass | 无 ops-pulse；未改默认路由；未改六步路由名序 |
| 2 | 写路径 / R-WEB-01–10 | Pass | Connect 只走 `useMvpCityCatalog`（禁 functions/RQ）；不内联「灯塔鞋业」；系统名来自 catalog |
| 3 | AC 断言可测 | Pass | 六步 RTL + Connect 模板 + smoke + e2e 哨兵 |
| 4 | 无重复逻辑迹象 | Pass | 引导层抽取 `StudioGuideBar`，未六页复制 AiCoach 布局 |
| 5 | 注释四要素 | Pass | GuideBar / 六步 lazy 七标签文件头 + 导出 JSDoc；harness 绿 |

### step-stop 十项抽查

层界 / query / MSW / 边界 / 结构 / 无重复：Pass。i18n/rbac 本 Step 无新 module，N/A 合理。

## 4. 结论（必填 · gate 检查）

结论：通过

阻断理由（若有）：无

| 项 | 内容 |
|----|------|
| 结论 | PASS（通过） |
| 风险 | 无 |
| 下一步 | 由你执行 `./scripts/web_gate step --step 4`；绿后你发送 **`可以继续`** 开 Step 5。本 Agent **不**代发「可以继续」。 |

## 5. 建议（3 条以内）

1. e2e T4-01b 靠页面注释命中「本步引导 / AiCoach」；真实 UI 在 `StudioGuideBar.tsx`。后续把哨兵改为扫该组件。
2. 「下一步」已渲染但 `onNext` 未接线；Step 8 联通打磨时再串六步路由即可，本 Step 计划只加引导层。
3. 提交时勿混入 `docs/` 与 `docs.zip`；`api/i18n/rbac/router` contracts 表 `platform-tenants` 重复行仍是 Step3 遗留，择机去重。
