# Verify 回合：阶段 1 Step 1 — STU-09 · 三轮复验

> **2026-07-06 决策修正**：web-admin 工程归属 **WEB-PROFILE**（见 `corrective-frontend-autonomy-2026-07-06.md`）。本文件历史结论中「web-admin 属 STU Step1」**已废止**。


> **plan**：`plan-1356-stage1-platform-stu001.md` · **对照** `step-stop-1407-step1.md` · `test-1409-step1-regression.md`  
> **复验原因**：`verify-1511-step1-reverify.md` 阻断（ruff · devkit PATH-SNAPSHOT）已修

- **step-stop**：`_factoryos_pipeline/2026-07-03/step-stop/step-stop-1407-step1.md`
- **Test 验收**：`_factoryos_pipeline/2026-07-03/test/test-1409-step1-regression.md`
- **对照 AC**：STU-09（`-k 'STU-09'`）

## 核对项

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | STU-09 行为 | **Pass** | operator 403 · integrator 200 · scaffold 3/3 |
| 2 | 写路径 / 红线 | **Pass** | GET studio · 无 Legacy 写 |
| 3 | RBAC 错误体 | **Pass** | `AUTH_STUDIO_FORBIDDEN` + `build_error_payload` |
| 4 | plan Step1 范围 | **Pass** | studio API · web-admin 壳/路由 · RBAC middleware |
| 5 | harness full | **Pass** | path consistency 0 hits · error-registry · DevKit web-admin OK |
| 6 | 静态质量 | **Pass** | ruff · pyright 0 errors |
| 7 | 联动链 | **Pass** | step-stop → test regression → 本文件 |

## 增量（相对 verify-1416 · 已纳入本轮门禁）

| 区域 | 状态 |
|------|------|
| `contracts/error-registry.yaml` + status_code handlers | harness 绿 |
| `web-admin` v1.7 基座（router · MSW · devkit） | DevKit harness 绿 · STU-09 scaffold AC 仍绿 |
| `WEB-S1` 验收轨 | 并行轨 · 非本 Step AC · 不阻断 STU-09 |

## 机械门禁

```bash
.venv/bin/pytest src/tests/integration/test_stu001_step1_stu09.py -v   # 3 passed
.venv/bin/python scripts/check_static_quality.py                      # OK
.venv/bin/python scripts/gate_cli.py step --step 1 -k 'STU-09'       # Gate step OK
```

落盘：`_factoryos_pipeline/2026-07-06/dev/07-18_gate-step_harness-full_step1.md`

## 结论（必填 · gate 检查）

结论：通过

阻断理由（若有）：无

## 建议

1. Dev 更新 `workflow_state.md` Step1 → Verify 绿。
2. 用户 **`可以继续`** 后，Step2 须 **`可以开始`**（STU-02/03/11 · integration API）。
3. WEB-S1 基座深度验收可单开 Test 轨，不阻塞 STU Step2。
