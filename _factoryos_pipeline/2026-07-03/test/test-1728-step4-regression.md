# Step 4 单步验收 · Test 硬性验收报告 · 阶段 1 STU-01/04/05

- **对照 plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md` · Step 4
- **对照 step-stop**：`_factoryos_pipeline/2026-07-03/step-stop/step-stop-1730-step4.md`
- **命名**：`test-1728-step4-regression.md`（HHmm=1728）
- **口令**：`回归验收 Step4`

## 1. git diff 改动面（本 Step）

| 路径 | 变更 | plan 预期落位 | 实际落位 | 结论 |
|------|------|---------------|----------|------|
| `connector_sdk/studio_integration.py` | mappings 放宽 | os_core | ✅ | PASS |
| `tenant_config_store.py` | secrets_ref Optional | os_core | ✅ | PASS |
| `tenant_service/service.py` | write_approved audit | os_core | ⚠️ 越界 import audit_service | 见 §6 |
| `graph_service/service.py` | freeze_graph_for_studio | os_core | ⚠️ 越界 import rule_engine | 见 §6 |
| `modules/graphs/controllers/graphs.py` | freeze 编排 | api 薄路由 | ✅ | PASS |

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | pytest / 证据 | 结果 |
|-------|--------|---------------|------|
| STU-01 | 六步 API 闭环无 Git | `test_STU01_onboard_*` | **PASS** |
| STU-04 | 开写双签 + audit | `test_STU04_write_approved_*` | **PASS** |
| STU-05 | graph freeze + audit | `test_STU05_graph_freeze_*` | **PASS** |
| STU-03 存量 | prove/shadow（Step2） | step2 套件 4/4 | **PASS** |
| integration 存量 | excl Step5 红 | 81 passed | **PASS** |
| workflow+contract | 存量 | 49 passed · **2 failed** | **FAIL** |

```bash
uv run pytest src/tests/integration/test_stu001_step4_studio_flow.py -v
# 3 passed in 0.53s

uv run pytest src/tests/integration/test_stu001_step2_integration_api.py -q
# 4 passed in 0.38s

uv run pytest src/tests/integration/ \
  --ignore=src/tests/integration/test_stu001_step5_package_copy.py -q
# 81 passed in 2.09s

uv run pytest src/tests/workflow/ src/tests/contract/ -q
# 49 passed, 2 failed in 4.28s
```

## 3. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | graphs controller → graph_service 编排 | ✅ |
| 写路径 | freeze / settings 经 service，无 Git 旁路 | ✅ |
| 红线 | STU-01 全 API 闭环 | ✅ |
| import 边界 | `check_import_boundaries.py` | ❌ 见 §6 |
| 注释 | 文件头 + 函数说明 | ✅ |

## 4. 已改动代码测试报告（本 Step）

| 用例ID | AC/接口 | 步骤 | 结果 |
|--------|---------|------|------|
| STU-01 | connect→discover→map→prove→graph→freeze→export | 全 200/201 | PASS |
| STU-04 | PUT `/v1/tenants/{id}/settings` write_approved | audit `integration.write_approved` ≥1 | PASS |
| STU-05 | graph freeze | audit `graph.frozen` 含 graph_id | PASS |

## 5. 架构与代码质量评估（本 Step）

- **功能**：Step4 AC 行为正确，integration 全量（excl Step5）81/81 绿。
- **分层债务**：`tenant_service` 直调 `audit_service`、`graph_service` 直调 `rule_engine`，与 `scripts/check_import_boundaries.py` 登记的白名单冲突（Step4 新增 import）。
- **自检缺口**：Dev step-stop 十项自检 #9 仅 ruff/pyright，未跑 import 边界存量测试。

## 6. 存量失败明细

### 6.1 `test_import_boundaries_script_passes`（**本 Step 改动面**）

```
tenant_service/service.py:15 — tenant_service must not import os_core.audit_service
  (allowed: platform_registry, shared_contracts)

graph_service/service.py:25-26 — graph_service must not import os_core.rule_engine
  (allowed: audit_service, shared_contracts)
```

**建议 Dev 回修方向（二选一/组合）**：

1. 扩展 `IMPORT_BOUNDARY_REGISTRY` 并更新 ADR/矩阵文档（若架构确认允许）；
2. 将 audit 写入上移到 api 层或经 `execution_service`/`mcp_gateway` 已有白名单路径编排；
3. `freeze_graph_for_studio` 改由 `rule_engine` 暴露编排入口，`graph_service` 仅回调 audit。

### 6.2 `test_workflow_state_can_test_blocked_without_plan_ok`（**次要 · 环境**）

`workflow_state.md` 当前 `phase: CAN_VERIFY`，测试归一化未覆盖该 phase，导致模拟 `CAN_TEST` 失败。非 Step4 业务逻辑，但阻塞 workflow 存量绿。

## 7. 结论

**结论：需改进**

| 维度 | 判定 |
|------|------|
| Step4 AC（STU-01/04/05） | **通过**（3/3） |
| integration 存量（excl Step5 红） | **通过**（81/81） |
| workflow + contract 存量 | **未通过**（2 FAIL） |

→ **禁止** 进入 Verify / `gate step 4`，须 Dev 回修 import 边界后 **【Test·Step 4 重新验收】**  
→ 若接受 import 边界债务临时放行，须回复 **`风险接受并继续`** 后方可进入 Verify
