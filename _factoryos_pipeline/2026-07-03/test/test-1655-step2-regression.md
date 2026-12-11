# Step 2 单步验收（复验）· Test 硬性验收报告 · 阶段 1 STU-02/03/11

- **对照 plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md` · Step 2
- **对照 step-stop**：`_factoryos_pipeline/2026-07-03/step-stop/step-stop-1638-step2.md`
- **前次**：`test-1644-step2-regression.md`（需改进 · K-01）
- **命名**：`test-1655-step2-regression.md`（HHmm=1655 · 复验）
- **口令**：`【Test·Step 2 重新验收】`

## 1. 复验背景

| 项 | 前次 | 本轮 |
|----|------|------|
| Step2 AC | 4/4 绿 | **4/4 绿** |
| integration 存量（excl Step3–5 红） | 73 passed · K-01 FAIL | **74 passed** |
| 修复 | — | 方案 A：`test_reconciliation_w6` 增加 `since` 时间窗 |

## 2. 硬性验收计划（执行记录）

| AC ID | 验收项 | 证据 | 结果 |
|-------|--------|------|------|
| STU-02 | connect/register · discover | `test_stu001_step2` ×2 | **PASS** |
| STU-03 | prove + shadow | `test_STU03_*` | **PASS** |
| STU-11 | secrets_ref | `test_STU11_*` | **PASS** |
| K-01 存量 | reconciliation ok | `test_K01_*` | **PASS** |
| workflow+contract | 存量 | 50 passed · 1 skipped | **PASS** |

```bash
uv run pytest src/tests/integration/test_stu001_step2_integration_api.py -v
# 4 passed in 0.52s

uv run pytest src/tests/integration/ \
  --ignore=test_stu001_step3_path_templates.py \
  --ignore=test_stu001_step4_studio_flow.py \
  --ignore=test_stu001_step5_package_copy.py -q
# 74 passed in 2.19s

uv run pytest src/tests/workflow/ src/tests/contract/ -q
# 50 passed, 1 skipped
```

## 3. K-01 修复核对（方案 A）

`test_reconciliation_w6.py` 新增 `_reconcile_since_marker()`，`run_reconciliation(..., since=since)` 仅扫本轮 L2 写，避免会话共享 SQLite 下历史 `execution_records` 污染。

## 4. 代码落位（unchanged · 仍 PASS）

- `integration.py` 薄路由 → `studio_integration` ✅
- `conftest` 会话共享 DB（STU-02 计数）+ K-01 `since` 隔离 ✅
- 未改 `web-admin/**` ✅

## 5. 结论

**结论：通过**

| 维度 | 判定 |
|------|------|
| Step2 AC（STU-02/03/11） | **通过** |
| integration 存量（excl Step3–5 红） | **通过**（74/74） |
| workflow + contract | **通过** |

→ 可进入 **Verify 新会话**：`【Verify回合】Step 2`
