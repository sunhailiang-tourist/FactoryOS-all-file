# Step 5 单步验收 · Test 硬性验收报告 · 阶段 1 STU-06/07/08 · STU 全量

- **对照 plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md` · Step 5
- **对照 step-stop**：`_factoryos_pipeline/2026-07-03/step-stop/step-stop-1746-step5.md`
- **命名**：`test-1750-step5-regression.md`（HHmm=1750）
- **口令**：`【Test·Step 5 验收】`

## 1. git diff 改动面（本 Step）

| 路径 | 变更 | plan 预期落位 | 实际落位 | 结论 |
|------|------|---------------|----------|------|
| `package_service/service.py` | 无本 Step 改动 | os_core（W7 存量） | ✅ | PASS |
| `api/modules/package/controllers/package.py` | 无本 Step 改动 | api 薄路由 | ✅ | PASS |
| `test_stu001_step5_package_copy.py` | 无改动 | Test 红测 | ✅ 已绿 | PASS |

**本 Step**：零新增业务代码 · 全量 STU + integration 回归验收盘。

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | pytest / 证据 | 结果 |
|-------|--------|---------------|------|
| STU-06 | Package export P-01 | `test_STU06_package_export_*` | **PASS** |
| STU-07 | 第二家 import + health | `test_STU07_second_tenant_*` | **PASS** |
| STU-08 | Runbook 禁止 YAML 手改 | `test_STU08_delivery_runbook_*` | **PASS** |
| STU-01～11 | step1～5 全量 | `test_stu001_step*.py` | **PASS**（17/17） |
| integration 全量 | 含 W6/W7 存量 | 84 passed | **PASS** |
| workflow+contract | 存量 | 50 passed · 1 skipped | **PASS** |
| import 边界 | 存量 | `check_import_boundaries.py` | **PASS** |

```bash
uv run pytest src/tests/integration/test_stu001_step5_package_copy.py -v
# 3 passed in 0.49s

uv run pytest src/tests/integration/test_stu001_step*.py -q
# 17 passed in 0.73s

uv run pytest src/tests/integration/ -q
# 84 passed in 3.46s

uv run pytest src/tests/workflow/ src/tests/contract/ -q
# 50 passed, 1 skipped in 4.67s

python scripts/check_import_boundaries.py
# Import boundaries OK
```

## 3. STU-001 全量 AC 矩阵（17/17）

| Step | 文件 | 用例数 | AC |
|------|------|--------|-----|
| 1 | `test_stu001_step1_stu09.py` | 1 | STU-09 |
| 2 | `test_stu001_step2_integration_api.py` | 4 | STU-02/03/11 |
| 3 | `test_stu001_step3_path_templates.py` | 4 | STU-10 |
| 4 | `test_stu001_step4_studio_flow.py` | 3 | STU-01/04/05 |
| 5 | `test_stu001_step5_package_copy.py` | 3 | STU-06/07/08 |
| **合计** | | **17** | **STU-01～11** |

## 4. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | package export/import 经 api → package_service | ✅ |
| 写路径 | import upsert Registry · 无 Git 旁路 | ✅ |
| 红线 | STU-08 Runbook 负向断言 | ✅ |
| 未改 web-admin | WEB-PROFILE 独立轨 | ✅ |

## 5. 架构与代码质量评估（本 Step）

- **交付形态**：Step5 为验收盘 Step，W7 已交付的 `package_service` 经全量回归确认 STU-06/07/08 绿。
- **全链路**：STU-01～11 共 17 项 integration 用例全部通过，阶段 1 平台打磨 AC 闭环。
- **存量**：84 integration + 50 workflow/contract + import 边界无回归。

## 6. 结论

**结论：通过**

| 维度 | 判定 |
|------|------|
| Step5 AC（STU-06/07/08） | **通过**（3/3） |
| STU-001 全量（STU-01～11） | **通过**（17/17） |
| integration 全量 | **通过**（84/84） |
| workflow + contract | **通过** |

→ 可进入 **Verify 新会话**：`【Verify回合】Step 5`  
→ Verify 绿后：`gate step 5 -k 'STU-06'` · 终轮 **`【Test·终轮回归】`** + `gate delivery`
