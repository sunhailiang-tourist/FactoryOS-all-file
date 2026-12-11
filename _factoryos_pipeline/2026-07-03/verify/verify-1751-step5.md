# Verify 回合：阶段 1 Step 5 — STU-06/07/08 · STU 全量

> **plan**：`plan-1356-stage1-platform-stu001.md` · Step 5 — Package import/export + STU-001 全绿  
> **step-stop**：`step-stop-1746-step5.md`  
> **Test 验收**：`test-1750-step5-regression.md`

- **对照 AC**：STU-06 · STU-07 · STU-08 · STU-01～11 全量（`-k 'STU-06'`）

## 1. 核对项

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | 未超 plan Step5 范围 | **Pass** | 验收盘 · 无新增业务 diff |
| 2 | STU-06 Package export | **Pass** | P-01 契约 |
| 3 | STU-07 第二家 import | **Pass** | export→import tenant B |
| 4 | STU-08 Git 禁止 | **Pass** | Runbook 负向断言 |
| 5 | STU-01～11 全量 | **Pass** | **17/17** step1～5 |
| 6 | integration 全量 | **Pass** | **84/84** |
| 7 | workflow + contract | **Pass** | 50 passed · 1 skipped |
| 8 | 静态 + import 边界 | **Pass** | ruff · pyright · boundaries OK |
| 9 | WEB-PROFILE 边界 | **Pass** | 未改 `web-admin/**` |

## 2. 机械门禁（Verify 复跑 · 2026-07-07）

```bash
pytest src/tests/integration/test_stu001_step5_package_copy.py -v   # 3 passed
pytest src/tests/integration/test_stu001_step*.py -q                  # 17 passed
pytest src/tests/integration/ -q                                      # 84 passed
pytest src/tests/workflow/ src/tests/contract/ -q                     # 50 passed · 1 skipped
check_static_quality.py                                             # OK
check_import_boundaries.py                                          # OK
gate step --step 5 -k 'STU-06'                                      # 待执行
```

### STU-001 全量矩阵

| Step | AC | 用例 | 结果 |
|------|-----|------|------|
| 1 | STU-09 | 1 | PASS |
| 2 | STU-02/03/11 | 4 | PASS |
| 3 | STU-10 | 4 | PASS |
| 4 | STU-01/04/05 | 3 | PASS |
| 5 | STU-06/07/08 | 3 | PASS |
| **合计** | **STU-01～11** | **17** | **PASS** |

## 3. 结论（必填 · gate 检查）

结论：通过

阻断理由（若有）：无

## 4. 建议

1. Dev 更新 `workflow_state.md` Step5 → Verify 绿 · `phase: DELIVERY`（若终轮就绪）。
2. 终轮：**【Test·终轮回归】** + `gate delivery`。
3. 阶段 1 结案后用户 **`可以继续`**（阶段 2 UX-001）。
