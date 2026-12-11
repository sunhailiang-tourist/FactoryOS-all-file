# 预开发说明：web-admin 基座 v1.7 · WEB-PROFILE S1

> **Charter 真源**：[plan-web-admin-profile-autonomy.md](./plan-web-admin-profile-autonomy.md)（前端自治 · 与 STU/后端零耦合）

- **日期**：2026-07-06
- **轨名**：**WEB-PROFILE**（**非** STU-001 · **非** 阶段 1 平台 plan 子 Step）
- **对照契约**：`contracts/acceptance/验收用例-WEB-PROFILE-前端工程自治.md`（W-01～W-05）
- **契约镜像**（只读消费）：umbrella 读 `contracts/openapi/`；standalone 读 `vendor/factoryos-contracts`
- **架构真源**：[ARCHITECTURE.md](../../../src/apps/web-admin/ARCHITECTURE.md) v1.7 · [ENGINEERING.md](../../../src/apps/web-admin/ENGINEERING.md) v1.3
- **明确排除**：Studio 业务 UI · `src/server/**` · pytest STU · 联调 · D1

## 1. 迭代目标

把 `web-admin` 从 **A- 治理增强型单仓** 提升到 **A+ 前端自治基座**：打通 **pinned 契约镜像** → 类型 → fetch → Query hooks → pages 数据链；**本地数据 = MSW/mock**；补 RTL 测试基座；**module-id 注册制不变**。

可测要点：

1. `pnpm codegen:api` 从 **pinned OpenAPI 镜像** 生成 `api/generated/openapi.d.ts`，harness 校验 freshness（**不** 要求后端实现任何 path）
2. TanStack Query 基座 `api/query/` 注入 bootstrap；pages 禁直引 `api/functions` 与 `@tanstack/react-query`
3. MSW + `test/setup.ts` + 至少 1 个 router/query RTL 冒烟（**无** live API）
4. `pnpm check` + `check_harness.py` 全绿；ARCHITECTURE/ENGINEERING 升 v1.7/v1.3

## 2. AC 对账表

| AC ID | 标题 | 本迭代 | 验证方式 |
|-------|------|--------|----------|
| W-01 | OpenAPI codegen 链 | 是 | harness `openapi_codegen_fresh` · `pnpm codegen:check` |
| W-02 | Query Server State 基座 | 是 | bootstrap QueryClient · `useStudioFlows` 示例 |
| W-03 | Query 层 ESLint + harness | 是 | pages 禁 fn 直引 · `query_layer_boundary` |
| W-04 | MSW + RTL 测试基座 | 是 | vitest jsdom · router mount 冒烟 |
| W-05 | 文档与 profile 对账 | 是 | ARCHITECTURE v1.7 · ENGINEERING v1.3 · devkit.profile |

**禁止** STU-01～11 / pytest 作为本 plan 验收盘；**禁止** 在本 plan 内写 Studio 业务页或改 `src/server/**`。

## 3. 红线对账

| 红线 | 本迭代涉及 | 负向测试 |
|------|------------|----------|
| 编码绝对门禁 | 新文件 7 标签 · README | harness file_headers |
| pages 禁 fetch | 延续 + 禁 fn 直引 | ESLint + harness |
| contracts 对账 | 新增 query/generated/mocks contracts | harness registry_contracts |

## 4. 契约镜像（codegen · 非后端交付）

| 来源 | 用途 |
|------|------|
| pinned OpenAPI export | `api/generated/openapi.d.ts` 类型镜像 |
| MSW handlers | 示例 hook 的 **唯一** 运行时数据源（vitest / `VITE_MSW=1`） |

> **废止**：以「某 REST path 是否已在 server 实现」作为 WEB-PROFILE 前置条件。

## 5. 模块与文件

| 模块 | 路径 | 变更 |
|------|------|------|
| 契约类型 | `src/api/generated/` | **新增** codegen |
| Server State | `src/api/query/` | **新增** client · keys · hooks |
| Mock | `src/mocks/` | **新增** MSW handlers |
| 测试基座 | `src/test/` | **新增** setup · render |
| 工程 | `package.json` · `vitest.config.ts` · `eslint.config.js` | 扩展 |
| Harness | `scripts/check_codegen_fresh.py` · `devkit.profile.yaml` | **新增** check |
| 文档 | `ARCHITECTURE.md` · `ENGINEERING.md` | v1.7 · v1.3 |

## 6. 分步计划

### Step 0 — 规划落盘

| 项 | 内容 |
|----|------|
| AC ID | W-01～W-05（规划对账） |
| 交付 | 本 plan · ARCHITECTURE v1.7 结构树 · 用户 **确认规划** |
| Harness 验收盘 | `./scripts/gate plan` |

### Step 1 — OpenAPI codegen

| 项 | 内容 |
|----|------|
| AC ID | W-01 |
| 模块路径 | `api/generated/` · `pnpm codegen:api` · `check_codegen_fresh.py` |
| Harness 验收盘 | `./scripts/gate step --step 1 -k 'W-01'` |

### Step 2 — TanStack Query 基座

| 项 | 内容 |
|----|------|
| AC ID | W-02 |
| 模块路径 | `api/query/` · `bootstrap.tsx` · 示例 hook（MSW 驱动） |
| Harness 验收盘 | `./scripts/gate step --step 2 -k 'W-02'` |

### Step 3 — Query 层界 ESLint + harness

| 项 | 内容 |
|----|------|
| AC ID | W-03 |
| 模块路径 | `eslint.config.js` · `check_harness.py` query_layer_boundary |
| Harness 验收盘 | `./scripts/gate step --step 3 -k 'W-03'` |

### Step 4 — MSW + RTL 基座测试

| 项 | 内容 |
|----|------|
| AC ID | W-04 |
| 模块路径 | `mocks/` · `test/` · `vitest.config.ts` |
| Harness 验收盘 | `./scripts/gate step --step 4 -k 'W-04'` |

### Step 5 — 文档 · profile · 全量绿

| 项 | 内容 |
|----|------|
| AC ID | W-05 |
| 模块路径 | ENGINEERING v1.3 · devkit.profile · create-module 模板 |
| Harness 验收盘 | `pnpm check` · `check_harness.py` · `./scripts/gate step --step 5 -k 'W-05'` |

## 7. Harness 验收盘（全局）

```bash
cd src/apps/web-admin
pnpm check
python scripts/check_harness.py
# umbrella（可选 · 仅改 web-admin 时）
cd ../../.. && ./scripts/gate step --step N -k 'W-0N'
```

## 8. 与联调轨关系

- **本 plan 完成前**：STU plan **不得** 将 web-admin 业务页写入 Step 验收盘
- **联调阶段**（STU Step4+）：业务 pages 接 API；**前置** WEB-PROFILE `W-01～W-05` 已绿
- **验收盘唯一真源**：`cd src/apps/web-admin && ./scripts/activate.sh`
