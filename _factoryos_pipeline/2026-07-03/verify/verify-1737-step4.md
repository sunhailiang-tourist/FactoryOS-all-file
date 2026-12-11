# Verify 回合：阶段 1 Step 4 — STU-01/04/05

> **plan**：`plan-1356-stage1-platform-stu001.md` · Step 4 — Studio 六步闭环 + 开写/冻结 Audit  
> **step-stop**：`step-stop-1730-step4.md`  
> **Test 验收**：`test-1736-step4-regression.md`（复验 · import 边界回修后）

- **对照 AC**：STU-01 · STU-04 · STU-05（`-k 'STU-01'`）

## 1. 核对项

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | 未超 plan Step4 范围 | **Pass** | API 闭环 · audit · 无 Step5 package 全量 |
| 2 | 写路径 / 红线 R03/R09 | **Pass** | freeze 前禁写回归 · 无 Git 旁路 |
| 3 | STU-01 六步闭环 | **Pass** | connect→export 全 API |
| 4 | STU-04 开写双签 | **Pass** | `integration.write_approved` audit |
| 5 | STU-05 graph freeze | **Pass** | `graph.frozen` audit |
| 6 | import 边界 | **Pass** | audit/ruleset 编排上移 api controller |
| 7 | 存量回归 | **Pass** | integration 81/81 · workflow+contract 51/51 |
| 8 | 静态质量 | **Pass** | ruff · pyright 0 errors |
| 9 | WEB-PROFILE 边界 | **Pass** | 未改 `web-admin/**`（联调轨后端验收盘） |

## 2. 机械门禁（Verify 复跑 · 2026-07-07）

```bash
pytest src/tests/integration/test_stu001_step4_studio_flow.py -v   # 3 passed · 0.74s
pytest src/tests/integration/ --ignore=...step5... -q                 # 81 passed · 3.85s
pytest src/tests/workflow/ src/tests/contract/ -q                   # 51 passed
check_static_quality.py                                             # OK
check_import_boundaries.py                                        # OK
gate step --step 4 -k 'STU-01'                                      # FAIL（workflow phase）
```

### Step4 AC 明细

| 用例 | ID | 结果 |
|------|-----|------|
| onboard API 闭环 | STU-01 | PASS |
| write_approved audit | STU-04 | PASS |
| graph freeze audit | STU-05 | PASS |

## 3. 回修核对（相对 test-1728）

| 阻断项 | Verify |
|--------|--------|
| tenant_service → audit_service | **已关闭** · audit 在 `tenant.py` |
| graph_service → rule_engine | **已关闭** · freeze 在 `graphs.py` |
| workflow CAN_VERIFY phase | **已关闭** · 51/51 绿 |

## 4. gate step 复跑

| 子项 | 结果 |
|------|------|
| harness + pytest STU-01 | **OK** |
| static quality | **OK** |
| test regression | **OK** |
| check_verify | **OK** |
| check_pipeline | **OK** · `phase: CAN_CODE`（Dev 回修 workflow_state） |

## 5. 结论（必填 · gate 检查）

结论：通过

阻断理由（若有）：无（workflow phase 已回 `CAN_CODE`）

**代码/AC 面**：STU-01/04/05 · 存量 · import 边界 · static **均已绿**。

## 6. 建议

1. `./scripts/gate step --step 4 -k 'STU-01'` 结案。
2. gate 绿后用户 **`可以继续`** · Step5 须 **`可以开始`**。
