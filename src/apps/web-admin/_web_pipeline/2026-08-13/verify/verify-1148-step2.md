# Verify 回合：Step 2 — SaaS 壳与城市首页

> **新会话只读审阅**（不改业务码）。  
> 落盘：`_web_pipeline/2026-08-13/verify/verify-1148-step2.md`  
> 口令：`【WebVerify回合】Step 2`

- **plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **step-stop**：`_web_pipeline/2026-08-13/step-stop/step-stop-1143-step2.md`
- **Test 单步**：`_web_pipeline/2026-08-13/test/test-1145-step2-regression.md`（结论：通过；前次 `test-1129` 阻断已由实现+复验闭合）
- **对照 AC**：M-01 · M-08 · §8.1 · W-04

## 1. 只读输入（Verify Agent 须阅读）

- [x] plan 本 Step 段落（路径 / AC / 验收盘 / §8.1）
- [x] `git diff` 本 Step 改动（web-admin 工作区 + 未跟踪）
- [x] step-stop 十项自检
- [x] WEB 契约：router/layout/api/store/i18n/rbac/config `contracts/README.md` · WEB-00/01 · WEB-REDLINES

## 2. WEB-VERIFY 核对清单

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | plan Step 2 范围 = 本 Step git 改动 | Pass | 见 §2.1 |
| 2 | 追踪链 contracts ↔ registry ↔ i18n ↔ rbac | Pass | `city-home`：router `city.home` `/city/home` · i18n ns · `city.home.view` · store `city/home` · query `useMvpCityCatalog`；layout `city`/`platform` 已登记 |
| 3 | `check_boundary_lock.py` 绿 | Pass | `OK: web-admin boundary lock (static)`（2026-08-17 11:48 复跑） |
| 4 | `check_harness.py` 绿 | Pass | `OK: web-admin DevKit harness (...)` |
| 5 | Test 报告与命令可复现 | Pass | 见 §2.2；与 `test-1145` 一致 |
| 6 | 无未授权结构变更 | Pass | 未增删 12 sector；`create:module` 在已有 sector 内扩 `city-home` / layout domain |
| 7 | 无 FactoryOS 越权路径 | Pass | 本 Step 源码未写 `server/` · `h5-worker` · FactoryOS `contracts/` lock · `templates/frontend-devkit` |

### 2.1 范围对账（plan vs 工作区）

| 路径 | plan | 实际 | 判定 |
|------|------|------|------|
| `layout/modules/city` | 城市壳 | `CityShellLayout` · prefix `/city` · 顶栏端/角色/AI | Pass |
| `layout/modules/platform` | 平台壳 | `PlatformShellLayout` · prefix `/platform` · 无四象限 | Pass |
| `pages/city-home` | create:module | `CityHomePage.lazy.tsx` 四象限 + test/stories + contracts | Pass |
| query / functions | R-WEB-04（本步为消费 catalog） | `useMvpCityCatalog` → `getMvpCityCatalog` → MSW `mvp-city` | Pass |
| `pages/platform-tenants` | Step 3 | **未建** | Pass（未超范围） |
| 默认路由 | Step 8 | 仍 `Navigate to="/studio"` | Pass |
| `scripts/check_harness.py` | 非 plan 路径 | rbac 校验改为合并 `modules/*/registry.ts` | 备注：配套多域 rbac，未改 lock / profile / 12 sector |

工作区另有 `docs/` 未跟踪与 `docs.zip` 删除，**不属于**本 Step；提交时须隔离。

### 2.2 测试复现（本回合独立复跑）

```text
$ cd src/apps/web-admin
$ pnpm vitest run src/pages/city-home src/layout/modules/city src/layout/modules/platform src/api/query/hooks/useMvpCityCatalog.test.tsx
→ Test Files  4 passed (4) · Tests  8 passed (8)

$ pnpm exec playwright test e2e/step2-city-home-contracts.spec.ts
→ 3 passed (1.6s)

$ bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ bash scripts/py.sh scripts/check_harness.py
→ OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)
```

| 用例 | AC | 结果 |
|------|-----|------|
| T2-01 / T2-02 | §8.1 · M-08 | Pass |
| T2-03 / T2-03b / T2-04 | M-01 | Pass |
| T2-05 / T2-05b | layout 登记 | Pass |
| T2-06 | M-08 · W-02 query+MSW | Pass |
| e2e T2-01/05/06 | W-04 · 层界哨兵 | Pass |

前次 `test-1129` 阻断（无实现 / 无 step-stop / 无 code.ok）已闭合。

## 3. 核对项（Pass/Fail）

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | 未超 plan 范围 | Pass | 无 platform-tenants 页；未改默认路由 |
| 2 | 写路径 / R-WEB-01–10 | Pass | pages 仅走 `useMvpCityCatalog`（禁 functions/RQ）；假数据不内联「灯塔鞋业」；layout/store glob 未手改聚合器；i18n/rbac 子表为 create:module 域扩展 |
| 3 | AC 断言可测 | Pass | M-01/M-08/§8.1/W-04 均有 RTL 或 e2e 断言 |
| 4 | 无重复逻辑迹象 | Pass | catalog 复用 Step1 `handlers/mvp-city`；页面按 tenantId 切片 |
| 5 | 注释四要素 | Pass | 新业务 `.ts/.tsx` 七标签文件头 + 导出函数 JSDoc + 关键函数体 `//`；harness 绿 |

### step-stop 十项抽查

层界 / 追踪链 / i18n / rbac / query / MSW / 边界 / 结构 / 无重复：与 step-stop 一致为 Pass。默认路由仍 `/studio` 属计划内。

## 4. 结论（必填 · gate 检查）

结论：通过

阻断理由（若有）：无

| 项 | 内容 |
|----|------|
| 结论 | PASS（通过） |
| 风险 | 无 |
| 下一步 | 由你执行 `./scripts/web_gate step --step 2`；绿后你发送 **`可以继续`** 开 Step 3。本 Agent **不**代发「可以继续」。 |

## 5. 建议（3 条以内）

1. `handlers/index.ts` 导入了 `cityhomeHandlers` 却未聚合（create:module 占位 `/v1/city/home`）。删未使用 import，勿把非 `mvp-city` 业务假数据挂进 MSW。
2. §8.1「钉钉/金蝶状态灯」目前只展示系统名；后续打磨补 `online/shadow` 状态，勿空壳占位到终轮。
3. 提交本 Step 时勿混入 `docs/` 与 `docs.zip` 删除。
