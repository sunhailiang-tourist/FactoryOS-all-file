# Verify 回合：Step 1 — Mock 城市数据 + AI 壳

> **新会话只读审阅**（不改业务码）。  
> 落盘：`_web_pipeline/2026-08-13/verify/verify-1106-step1.md`  
> 口令：`【WebVerify回合】Step 1`

- **plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **step-stop**：`_web_pipeline/2026-08-13/step-stop/step-stop-1352-step1.md`
- **Test 单步**：`_web_pipeline/2026-08-13/test/test-1101-step1-regression.md`（结论：通过；前次 `test-1053` 需改进已闭合）
- **对照 AC**：M-07 · M-08 · W-02/W-04（W-02 按 plan 延期 Step 8）· M-09

## 1. 只读输入（Verify Agent 须阅读）

- [x] plan 本 Step 段落（路径 / AC / 验收盘）
- [x] `git diff` 本 Step 改动（web-admin 工作区 + 未跟踪）
- [x] step-stop 十项自检
- [x] WEB 契约：`store/contracts/README.md` · mocks 索引 · WEB-00/01 · WEB-REDLINES（本 Step 无新 OpenAPI path，R-WEB-07 允许 fixture）

## 2. WEB-VERIFY 核对清单

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | plan Step 1 范围 = 本 Step git 改动 | Pass | 见 §2.1 |
| 2 | 追踪链 contracts ↔ registry ↔ i18n ↔ rbac | Pass | 本 Step 无新 page module；`mvp-session` 已入 store 索引且 `STORE_MODULE_ENTRIES` 可 glob；i18n/rbac/query N/A |
| 3 | `check_boundary_lock.py` 绿 | Pass | `OK: web-admin boundary lock (static)`（2026-08-17 11:05 复跑） |
| 4 | `check_harness.py` 绿 | Pass | `OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)` |
| 5 | Test 报告与命令可复现 | Pass | 见 §2.2；与 `test-1101` 一致 |
| 6 | 无未授权结构变更 | Pass | 未增删 12 sector；新目录均在已有 `mocks/` · `components/` · `store/modules/` |
| 7 | 无 FactoryOS 越权路径 | Pass | 本 Step 源码未写 `server/` · `h5-worker` · FactoryOS `contracts/` lock · `templates/frontend-devkit` |

### 2.1 范围对账（plan vs 工作区）

| 路径 | plan | 实际 | 判定 |
|------|------|------|------|
| `src/mocks/mvp-city/**` | 集中假数据 | tenants/systems/roles/ops/assets/ai-scripts + types/index/README | Pass |
| `src/mocks/handlers/mvp-city.ts` + `handlers/index.ts` | 只读 catalog | `GET /v1/mvp-city/catalog` ← `mvpCityCatalog`；handler 无租户/系统字面量 | Pass |
| `src/components/ai-coach/**` | AiCoach 壳 | 旁白/建议/采纳 + RTL | Pass |
| `src/store/modules/mvp-session/**` | session/role | surface/role/tenantId + registry 导出 | Pass |
| `e2e/step1-mvp-city-contracts.spec.ts` | W-04 冒烟 | 源码落盘哨兵 3 绿 | Pass |
| `pages/city-home` 等 | Step 2+ | **未建** | Pass（未超范围） |
| `src/mocks/mvp-city/chains.ts` | Step 1 路径表曾列出 | **未建** | 建议，非阻断（test-plan API / T1-01 未要求；业务链属 Step 7） |

工作区另有 `docs/` 未跟踪与 `docs.zip` 删除，**不属于**本 Step / 非 web-admin 业务；不计入超范围，提交时须隔离。

### 2.2 测试复现（本回合独立复跑）

```text
$ cd src/apps/web-admin
$ pnpm vitest run src/mocks/mvp-city.test.ts src/components/ai-coach/AiCoach.test.tsx src/store/modules/mvp-session/mvp-session.test.ts
→ Test Files  3 passed (3) · Tests  5 passed (5)

$ pnpm exec playwright test e2e/step1-mvp-city-contracts.spec.ts
→ 3 passed (1.3s)

$ FACTORYOS_ROOT=<repo-root> bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ FACTORYOS_ROOT=<repo-root> bash scripts/py.sh scripts/check_harness.py
→ OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)
```

| 用例 | AC | 结果 |
|------|-----|------|
| T1-01 / T1-01b / T1-02 | M-08 | Pass |
| T1-03 | M-07 | Pass |
| T1-04 | Step1-role | Pass |
| e2e 源码哨兵 | W-04 | Pass |
| W-02 Query+MSW/RTL | plan 列 Step 1·8 | 延期 Step 8（Test 已记录；本 Step 无 query 层，合理） |
| M-09 无 H5 | 改动面无 h5-worker | Pass |

上次 `test-1053` 三项（store 索引、`STORE_MODULE_ENTRIES`、AiCoach `//` 注释）在源码与 harness 中已闭合。

## 3. 核对项（Pass/Fail）

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | 未超 plan 范围 | Pass | 无 Step 2+ 页面模块；无默认路由改动 |
| 2 | 写路径 / R-WEB-01–10 | Pass | 验收盘为 web_gate/activate 路径；无越权；层界无 pages 直引 functions；新 store 走 glob 非手改聚合 `store/registry.ts` |
| 3 | AC 断言可测 | Pass | M-07/M-08/角色/W-04 均有 vitest 或 e2e 断言 |
| 4 | 无重复逻辑迹象 | Pass | 假数据集中 `mvp-city/`；handlers 只读 catalog |
| 5 | 注释四要素 | Pass | 新 `.ts/.tsx` 七标签文件头；导出函数 JSDoc；AiCoach 函数体中文 `//`；harness export JSDoc 绿 |

### step-stop 十项抽查

与 step-stop 一致：层界 / MSW / 边界 / 结构 Pass；i18n·rbac·query 本 Step N/A。未改默认路由（城市首页 Step 2）属计划内。

## 4. 结论（必填 · gate 检查）

结论：通过

阻断理由（若有）：无

| 项 | 内容 |
|----|------|
| 结论 | PASS（通过） |
| 风险 | 无 |
| 下一步 | 由你执行 `./scripts/web_gate step --step 1`；绿后你发送 **`可以继续`** 开 Step 2。本 Agent **不**代发「可以继续」。 |

## 5. 建议（3 条以内）

1. Step 7 工作台前补 `mvp-city` 业务链数据（plan 曾写 `chains.ts`），避免页面内联。
2. W-02（Query + MSW/RTL）按 plan 在 Step 8 补齐，勿在中间 Step 宣称全绿 activate。
3. 提交本 Step 时勿混入 `docs/` 与 `docs.zip` 删除。
