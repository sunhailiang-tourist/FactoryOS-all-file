# Verify 回合：阶段 1 Step 2 — STU-02/03/11

> **plan**：`plan-1356-stage1-platform-stu001.md` · Step 2 — integration 六步 API 补齐  
> **step-stop**：`step-stop-1638-step2.md`  
> **Test 验收**：`test-1655-step2-regression.md`（复验 · 方案 A K-01 修复后）

- **对照 AC**：STU-02 · STU-03 · STU-11
- **Harness 关键字**：`-k 'STU-02'`

## 1. 核对项

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | 未超 plan Step2 范围 | **Pass** | integration API · connector_sdk · 无 web-admin |
| 2 | 写路径 / 红线 R01/R07 | **Pass** | api 薄路由 · prove shadow · 不写 Legacy |
| 3 | STU-02 Registry 经 API | **Pass** | connect/register · discover · system_relations 计数增 |
| 4 | STU-03 Shadow Prove | **Pass** | prove 200 · shadow 下 execute simulated/403 |
| 5 | STU-11 secrets_ref | **Pass** | 明文 422 或响应无回显 |
| 6 | 分层 | **Pass** | `integration.py` → `studio_integration.py` |
| 7 | 存量回归 | **Pass** | integration 74/74 · workflow+contract 50+1 skip |
| 8 | 静态质量 | **Pass** | ruff · pyright 0 errors |
| 9 | K-01 方案 A | **Pass** | `since` 时间窗 · 会话 DB 不污染 |
| 10 | WEB-PROFILE 边界 | **Pass** | 未改 `web-admin/**` |

## 2. 机械门禁（Verify 复跑 · 2026-07-07）

```bash
.venv/bin/pytest src/tests/integration/test_stu001_step2_integration_api.py -v   # 4 passed · 0.54s
.venv/bin/pytest src/tests/integration/ --ignore=...step3...step4...step5... -q  # 74 passed · 2.24s
.venv/bin/pytest src/tests/workflow/ src/tests/contract/ -q                      # 50 passed · 1 skipped
.venv/bin/python scripts/check_static_quality.py                                 # OK
.venv/bin/python scripts/gate_cli.py step --step 2 -k 'STU-02'                  # 待本文件落盘后执行
```

### Step2 AC 明细

| 用例 | ID | 结果 |
|------|-----|------|
| connect/register 落库 | STU-02 | PASS |
| discover CMV 候选 | STU-02-discover | PASS |
| prove + shadow | STU-03 | PASS |
| mappings secrets_ref | STU-11 | PASS |

## 3. 接口落位（plan 对账）

| 方法 | 路径 | 状态 |
|------|------|------|
| POST | `/v1/integration/connect/register` | ✅ |
| POST | `/v1/integration/discover` | ✅ |
| PUT | `/v1/integration/mappings/{packId}` | ✅ |
| POST | `/v1/integration/prove/run` | ✅ |

## 4. 结论（必填 · gate 检查）

结论：通过

阻断理由（若有）：无

## 5. 建议

1. Dev 更新 `workflow_state.md` Step2 → Verify 绿。
2. 用户 **`可以继续`** 后，Step3 须 **`可以开始`**（STU-10 · path 模板）。
3. blueprint/validate 若 plan 列出可 Step3 一并或补登记。
