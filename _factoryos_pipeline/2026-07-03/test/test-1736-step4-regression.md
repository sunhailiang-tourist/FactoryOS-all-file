# Step 4 单步验收（复验）· Test 硬性验收报告 · 阶段 1 STU-01/04/05

- **对照 plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md` · Step 4
- **对照 step-stop**：`_factoryos_pipeline/2026-07-03/step-stop/step-stop-1730-step4.md`
- **前次**：`test-1728-step4-regression.md`（需改进 · import 边界红）
- **命名**：`test-1736-step4-regression.md`（HHmm=1736 · 复验）
- **口令**：`【Test·Step 4 重新验收】`

## 1. 复验背景

| 项 | 前次 | 本轮 |
|----|------|------|
| Step4 AC | 3/3 绿 | **3/3 绿** |
| integration 存量（excl Step5 红） | 81/81 绿 | **81/81 绿** |
| workflow+contract | 49 passed · 2 FAIL | **51 passed** |
| import 边界 | FAIL | **OK** |

**Dev 回修要点**：

- STU-04 audit 上移至 `api/modules/tenant/controllers/tenant.py`（`tenant_service` 不再 import `audit_service`）
- STU-05 freeze 回退 `graphs` controller 调 `freeze_graph_version`（`graph_service` 不再 import `rule_engine`）
- `test_plan_gate_absolute.py` 归一化 `phase: CAN_VERIFY`

## 2. 硬性验收计划（执行记录）

| AC ID | 验收项 | 证据 | 结果 |
|-------|--------|------|------|
| STU-01 | 六步 API 闭环 | `test_STU01_onboard_*` | **PASS** |
| STU-04 | 开写双签 + audit | `test_STU04_write_approved_*` | **PASS** |
| STU-05 | graph freeze + audit | `test_STU05_graph_freeze_*` | **PASS** |
| STU-03 存量 | prove/shadow | step2 套件 4/4 | **PASS** |
| import 边界 | 存量 | `check_import_boundaries.py` | **PASS** |
| workflow+contract | 存量 | 51 passed | **PASS** |

```bash
uv run pytest src/tests/integration/test_stu001_step4_studio_flow.py -v
# 3 passed in 0.53s

uv run pytest src/tests/integration/test_stu001_step2_integration_api.py -q
# 4 passed in 0.38s

uv run pytest src/tests/integration/ \
  --ignore=src/tests/integration/test_stu001_step5_package_copy.py -q
# 81 passed in 2.26s

uv run pytest src/tests/workflow/ src/tests/contract/ -q
# 51 passed in 4.67s

python scripts/check_import_boundaries.py
# Import boundaries OK
```

## 3. 代码落位（回修后）

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | audit 编排于 api/tenant；graph freeze 经既有 service | ✅ |
| import 边界 | tenant_service · graph_service 白名单合规 | ✅ |
| 红线 | STU-01 全 API · 无 Git 旁路 | ✅ |
| 未改 web-admin | WEB-PROFILE 独立轨 | ✅ |

## 4. 结论

**结论：通过**

| 维度 | 判定 |
|------|------|
| Step4 AC（STU-01/04/05） | **通过**（3/3） |
| integration 存量（excl Step5 红） | **通过**（81/81） |
| workflow + contract | **通过**（51/51） |

→ 可进入 **Verify 新会话**：`【Verify回合】Step 4`
