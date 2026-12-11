# 预开发说明：阶段 1b · STU-UI · Studio 六步真 API 联调

- **日期**：2026-07-08
- **阶段**：**1b_stu_ui**（[PLATFORM-FIRST-EXECUTION-STRATEGY.md](../../../.cursor/factoryos/PLATFORM-FIRST-EXECUTION-STRATEGY.md) v1.1.0）
- **前置**：1a STU-API ✅ · 1a.5 CMNT ✅ · WEB-PROFILE `frontend-devkit 2.0.0-s5` ✅
- **对照契约**：`contracts/openapi/工厂操作系统-v1.1.yaml` · `contracts/acceptance/验收用例-STU-001-Studio配置主路径.md` · `docs/文档/规格说明/Integration-Studio规格.md`
- **硬 Gate**：STU-001 §一 P0 **浏览器内** 六步主路径闭合（非仅 pytest）
- **代码域**：**仅** `src/apps/web-admin/**`（`api/functions` · `api/query` · `pages/studio-*` · `mocks` 对齐 · `e2e/`）
- **明确排除**：`src/server/os_core/**`（bugfix+ADR 除外）· `h5-worker` · 钉钉 · 哈森 · D1 宣告

## 1. 迭代目标

在 **仅 Studio + 浏览器** 环境下，顾问走完 connect→discover→map→prove→freeze→export（含第二家 import 向导），**主路径接真 API**（`VITE_MSW=0`），满足 STU-001 P0 产品语义。

可测要点：

1. 六步页面由占位 → 可提交表单的联调 UI（每层 `api/functions` + `query/hooks`）
2. MSW 路径与 OpenAPI 对齐；开发默认 MSW，E2E/联调验收盘 `VITE_MSW=0`
3. Prove 步 Shadow + 开写双签、Freeze 步 graph 冻结 **上屏** 并有 Audit 反馈
4. Export/Import 向导支撑第二家复制（STU-07 KPI）
5. `integrator` 可走通 · `operator` `/studio/*` 403 · `activate.sh` 绿

## 2. AC 对账表

| AC ID | STU-001 映射 | 本迭代 | 验证方式 |
|-------|--------------|--------|----------|
| STU-UI-01 | STU-01 零仓库主路径 | 是 | Playwright `e2e/studio-flow.spec.ts` · 手工走通六步 |
| STU-UI-02 | STU-02 Registry 经 API | 是 | Connect register + Discover 后 UI 状态 · 回归 STU pytest 17/17 |
| STU-UI-03 | STU-03 Prove/Shadow | 是 | Prove 页 Shadow 开关 · prove/run 真 API |
| STU-UI-04 | STU-04 开写双签 | 是 | Prove 步签字 UI · Audit `integration.write_approved` |
| STU-UI-05 | STU-05 Freeze 上屏 | 是 | Freeze 步 submit/freeze · 无 API 绕过 UI |
| STU-UI-06 | STU-06 Package export | 是 | Export 下载 JSON · `POST /v1/packages/export` |
| STU-UI-07 | STU-07 第二家 import | 是 | Import 向导 UI · path 模板选择 |
| STU-UI-08 | STU-09 integrator RBAC | 是 | Vitest/Playwright operator 403 |
| STU-UI-09 | STU-10/11 模板+凭证 | 是 | Connect 步 path 模板 · secrets_ref 非明文 |
| STU-UI-10 | STU-08 禁止 Git 配置 | 是 | 交付记录 · 流程无 YAML 编辑步骤 |

**回归保绿**：1a STU pytest 17/17 · integration 84/84 · `gate pr` server 切片

## 3. 红线对账

| 红线 | 本迭代 | 负向测试 |
|------|--------|----------|
| WEB-00 独立边界 | 仅改 web-admin | `check_boundary_lock` |
| WEB-01 架构锁 | 不增 sector · 不改 lock | `check_harness` architecture_lock |
| STU-R1～R5 | UI 为唯一 publish 路径 | E2E 无手改 integration YAML |
| R07 Shadow 先行 | Prove 未批无生产写 | STU-03 回归 + UI 提示 |
| pages 禁 fetch | 经 query hooks | ESLint + harness |

**禁止**：pages 直引 `api/functions` · 手改 `api/generated` · 为联调改 server 业务逻辑

## 4. 接口清单（web-admin 须接线）

| 步 | 方法 | 路径 | api id（拟） | 现状 |
|----|------|------|-------------|------|
| connect | POST | `/v1/integration/connect/test` | `studio.connect.test` | fn 有 · 页未接 |
| connect | POST | `/v1/integration/connect/register` | `studio.connect.register` | 待增 fn |
| discover | POST | `/v1/integration/discover` | `studio.discover.run` | 待增 |
| discover | POST | `/v1/integration/blueprint/validate` | `studio.discover.validate` | 待增 |
| map | PUT | `/v1/integration/mappings/{packId}` | `studio.map.save` | 待增 |
| prove | POST | `/v1/integration/prove/run` | `studio.prove.run` | 待增 |
| freeze | POST | `/v1/graphs/{id}/versions/{v}/submit` | `studio.freeze.submit` | 待增 |
| freeze | POST | `/v1/graphs/{id}/versions/{v}/freeze` | `studio.freeze.freeze` | 待增 |
| export | POST | `/v1/packages/export` | `studio.export.package` | 待增 |
| import | POST | `/v1/packages/import` | `studio.import.package` | 待增 |
| 读 | GET | `/v1/registry/*` · `/v1/studio/flows` | 已有 flows | 扩展 registry 读 |

**MSW 对齐**：废止 `studio-stubs.ts` 错误路径，按上表逐模块 `handlers/studio-*.ts`

## 5. 模块与文件

| 板块 | 路径 | 变更 |
|------|------|------|
| Connect | `pages/studio-connect/` · `api/functions/studio-connect/` · `api/query/hooks/useConnect*` | Step 1 |
| Discover | `pages/studio-discover/` · `api/functions/studio-discover/` | Step 2 |
| Map | `pages/studio-map/` · `api/functions/studio-map/` | Step 2 |
| Prove | `pages/studio-prove/` | Step 3 |
| Freeze | `pages/studio-freeze/` | Step 4 |
| Export/Import | `pages/studio-export/` | Step 5 |
| MSW | `mocks/handlers/studio-*.ts` | 每 Step 同步 |
| E2E | `e2e/studio-flow.spec.ts` | Step 6 |
| 契约 | `pages/*/contracts/README.md` · `api/contracts/README.md` | 每 Step 登记 |

## 6. 分步计划

### Step 1 — Connect 联调

| 项 | 内容 |
|----|------|
| AC ID | STU-UI-02 · STU-UI-09 |
| 接口 | connect/test · connect/register |
| 模块路径 | `studio-connect` pages · functions · hooks · store |
| Harness 验收盘 | `cd src/apps/web-admin && python scripts/check_harness.py` · `pnpm vitest run src/pages/studio-connect` |
| 风险 | secrets_ref 表单校验 · tenant/path 模板选择依赖 registry 读 API |

### Step 2 — Discover + Map 联调

| 项 | 内容 |
|----|------|
| AC ID | STU-UI-02 |
| 接口 | discover · blueprint/validate · mappings PUT |
| 模块路径 | `studio-discover` · `studio-map` |
| Harness 验收盘 | harness 绿 · vitest 两模块 |
| 风险 | Blueprint 上传 UX · mapping 编辑器最小可用 |

### Step 3 — Prove（Shadow + 开写双签）

| 项 | 内容 |
|----|------|
| AC ID | STU-UI-03 · STU-UI-04 |
| 接口 | prove/run · tenant settings（shadow） |
| 模块路径 | `studio-prove` |
| Harness 验收盘 | harness · vitest · Audit 字段展示 |
| 风险 | 双签 UI 与 Playbook G-WRITE-APPROVE 对齐 |

### Step 4 — Freeze 上屏

| 项 | 内容 |
|----|------|
| AC ID | STU-UI-05 |
| 接口 | graphs submit/freeze |
| 模块路径 | `studio-freeze` |
| Harness 验收盘 | harness · vitest |
| 风险 | graph id/version 上下文从上游步传递 |

### Step 5 — Export + Import 向导

| 项 | 内容 |
|----|------|
| AC ID | STU-UI-06 · STU-UI-07 |
| 接口 | packages/export · packages/import |
| 模块路径 | `studio-export` |
| Harness 验收盘 | harness · 下载 JSON · import 表单 |
| 风险 | 大 JSON 下载 · 第二家 path 模板预填 |

### Step 6 — E2E 主路径 + RBAC 闭合

| 项 | 内容 |
|----|------|
| AC ID | STU-UI-01 · STU-UI-08 · STU-UI-10 |
| 接口 | 六步串联 `VITE_MSW=0` |
| 模块路径 | `e2e/studio-flow.spec.ts` · smoke 升级 |
| Harness 验收盘 | `./scripts/activate.sh` 绿 · `pnpm e2e` · STU pytest 17/17 回归 |
| 风险 | 需本地 server+PG · CI 编排 |

## 7. Harness 验收盘（全局）

```bash
# L1 前端（每 Step）
cd src/apps/web-admin && python scripts/check_harness.py && pnpm check

# L2 平台回归（Step 6 / delivery）
uv run pytest src/tests/integration/test_stu001*.py -q
./scripts/gate delivery   # server 切片保绿
```

## 8. 界面字段对账（Studio 六步）

| 视图 | UI 字段 | 接口字段 | Step |
|------|---------|----------|------|
| Connect | tenantId · pathTemplate · secretsRef · edgeStatus | `tenant_id` · `secrets_ref` · connect/test body | 1 |
| Discover | blueprintFile · cmvCandidates | discover response · blueprint validate | 2 |
| Map | packId · fieldMappings | mappings PUT body | 2 |
| Prove | shadowMode · contractTestResult · approveSign | prove/run · write_approved | 3 |
| Freeze | graphId · version · submit/freeze | graphs API | 4 |
| Export | packageName · download | packages/export | 5 |
| Import | packageFile · overrides | packages/import | 5 |

## 注释门禁（须满足）

真源：`contracts/comment-gate-spec.md`

- 每个 `.ts/.tsx` 七标签文件头
- 每个 `export function` 含 JSDoc（功能/业务 + 上游/下游/怎么用）
- 复杂函数体 `//` 块注释 · `throw` 须写异常
