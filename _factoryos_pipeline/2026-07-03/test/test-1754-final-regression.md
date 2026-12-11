# 终轮全量回归 · 阶段 1 STU-001 兜底验收报告

- **对照 plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md`（Step 1～5 全量）
- **命名**：`test-1754-final-regression.md`（HHmm=1754）
- **口令**：`【Test·终轮回归】`（阶段 1 全 Step 链闭合 · commit 前）

## 1. 本轮 git diff 全量改动面（阶段 1 · STU 轨）

| 路径 | 变更 | plan Step | 落位合理 | 备注 |
|------|------|-----------|----------|------|
| `os_core/connector_sdk/studio_integration.py` | 新增 | 2/4 | ✅ | STU-02/03/11 · mappings |
| `os_core/platform_registry/path_template_store.py` | 新增 | 3 | ✅ | STU-10 path-a/b/c |
| `integration/catalog/path-templates/*.yaml` | 种子 | 3 | ✅ | |
| `integration/catalog/kingdee-mock.yaml` | 种子 | 2 | ✅ | mock Pack |
| `api/modules/integration/controllers/integration.py` | 薄路由 | 2 | ✅ | STU-02/03 |
| `api/modules/registry/controllers/registry.py` | 3 端点 | 3 | ✅ | STU-10 |
| `api/modules/tenant/controllers/tenant.py` | audit 编排 | 4 | ✅ | STU-04 |
| `api/modules/graphs/controllers/graphs.py` | freeze | 4 | ✅ | STU-05 |
| `os_core/tenant_service/service.py` | settings | 4 | ✅ | 无越界 import |
| `os_core/platform_registry/tenant_config_store.py` | secrets_ref | 2/4 | ✅ | STU-11 |
| `package_service/` · `api/modules/package/` | 存量 W7 | 5 | ✅ | STU-06/07 |
| `src/tests/integration/test_stu001_step*.py` | 17 用例 | Test | ✅ | STU-01～11 |
| `src/tests/integration/test_reconciliation_w6.py` | since 窗口 | 2 存量 | ✅ | K-01 隔离 |
| `src/tests/workflow/test_plan_gate_absolute.py` | CAN_VERIFY | 4 回修 | ✅ | |

**明确排除**：`src/apps/web-admin/**`（→ WEB-PROFILE 独立轨）· 无超 plan 业务文件。

## 2. 新增功能正确性（STU-001 AC 全量）

| AC ID | Step | 业务验收 | pytest 证据 | 结果 |
|-------|------|----------|-------------|------|
| STU-09 | 1 | integrator RBAC | `test_stu001_step1` | **PASS** |
| STU-02 | 2 | connect/register · discover | `test_STU02_*` ×2 | **PASS** |
| STU-03 | 2 | prove + shadow | `test_STU03_*` | **PASS** |
| STU-11 | 2 | secrets_ref | `test_STU11_*` | **PASS** |
| STU-10 | 3 | path 模板 + provision | `test_STU10_*` ×4 | **PASS** |
| STU-01 | 4 | 六步 API 闭环 | `test_STU01_*` | **PASS** |
| STU-04 | 4 | 开写双签 audit | `test_STU04_*` | **PASS** |
| STU-05 | 4 | graph freeze audit | `test_STU05_*` | **PASS** |
| STU-06 | 5 | Package export P-01 | `test_STU06_*` | **PASS** |
| STU-07 | 5 | 第二家 import | `test_STU07_*` | **PASS** |
| STU-08 | 5 | Runbook 禁止 YAML 手改 | `test_STU08_*` | **PASS** |

```bash
uv run pytest src/tests/integration/test_stu001_step*.py -q
# 17 passed

./scripts/gate step --step 5 -k 'STU-06'
# Gate step OK
```

## 3. 存量功能回归

| 域 | 回归范围 | 命令 | 结果 |
|----|----------|------|------|
| workflow | 红线/门禁/import 边界 | `pytest src/tests/workflow/` | **PASS** |
| contract | OpenAPI/Schema/CMV | `pytest src/tests/contract/` | **PASS** |
| integration | W1～W7 + STU 全量 | `pytest src/tests/integration/ -m 'not pending'` | **PASS** |

```bash
uv run pytest src/tests/contract src/tests/workflow src/tests/integration -m 'not pending' -q
# 134 passed · 1 skipped

python scripts/check_import_boundaries.py
# Import boundaries OK
```

## 4. 代码落位与优雅性（终轮）

| 维度 | 结论 | 说明 |
|------|------|------|
| 模块边界 | ✅ | api 薄路由 · 业务 os_core · catalog 种子 |
| 重复逻辑 | ✅ | studio_integration 集中 Integration 编排 |
| import 边界 | ✅ | Step4 回修后 tenant audit 上移 api |
| 与 plan 一致 | ✅ | web-admin 未混入 STU 轨 |
| 注释可读性 | ✅ | 文件头 + 函数四要素 |

## 5. 单步链闭合对账

| Step | Test 验收 | Verify | gate step |
|------|-----------|--------|-----------|
| 1 STU-09 | `test-1409-step1-regression.md` | `verify-1518` | ✅ |
| 2 STU-02/03/11 | `test-1655-step2-regression.md` | `verify-1656` | ✅ |
| 3 STU-10 | `test-1712-step3-regression.md` | `verify-1717` | ✅ |
| 4 STU-01/04/05 | `test-1736-step4-regression.md` | `verify-1737` | ✅ |
| 5 STU-06/07/08 | `test-1750-step5-regression.md` | `verify-1751` | ✅ |

## 6. 结论

**结论：通过**

| 维度 | 判定 |
|------|------|
| STU-001 P0（STU-01～11） | **通过**（17/17） |
| integration 全量 | **通过**（84/84） |
| workflow + contract + 全量回归 | **通过**（134 passed · 1 skipped） |
| 单步链 Step1～5 | **闭合** |

→ `./scripts/gate delivery` 绿后允许提示 **可以 commit** · 阶段 1 结案
