# Verify 回合：阶段 1 Step 1 — STU-09 · 增量复验（2026-07-06）

> **2026-07-06 决策修正**：web-admin 基座归属 **WEB-PROFILE**（见 `corrective-frontend-autonomy-2026-07-06.md`）。本 verify **仅** STU server 行为；**不** 等同 WEB-PROFILE 结案。

> **plan**：`plan-1356-stage1-platform-stu001.md` · **上轮** `verify-1416-step1.md`（gate step 曾绿）  
> **增量**：error-registry · web-admin v1.7 基座 · devkit standalone

- **step-stop**：`_factoryos_pipeline/2026-07-03/step-stop/step-stop-1407-step1.md`（**未更新**）
- **Test 验收**：`test-1409-step1-regression.md`（**未更新** · 无 WEB-PROFILE 落盘）
- **对照 AC**：STU-09（`-k 'STU-09'`）

## 核对项

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | STU-09 行为 | **Pass** | operator 403 · integrator 200 · scaffold 3/3 |
| 2 | 写路径 / 红线 | **Pass** | GET studio · 无 Legacy 写 |
| 3 | RBAC 增强 | **Pass** | `AUTH_STUDIO_FORBIDDEN` + `build_error_payload`（403 仍绿） |
| 4 | 未超 Step1 核心 | **备忘** | web-admin v1.7 / devkit / error-registry **增量较大** · 无新 step-stop |
| 5 | static quality | **Fail** | ruff I001 ×3（middleware · config/registry · handlers） |
| 6 | harness full | **Fail** | `audit_path_consistency` · devkit kernel PATH-SNAPSHOT forbidden_hits=38 |
| 7 | error-registry sync | **Pass** | harness 子项绿 |
| 8 | 16 API 域 | **Pass** | router registry 仍对齐 |

## 增量改动面（Verify 观察 · 无 Test 落盘）

| 路径 | 变更 | Step1 plan 对齐 |
|------|------|-----------------|
| `web-admin/` v1.7 | ARCHITECTURE · Query · MSW · vitest · devkit | **→ WEB-PROFILE 轨**（非 STU Step1） |
| `contracts/error-registry.yaml` | 错误码 SSOT | API 横切 · STU-09 403 格式升级 |
| `devkit/` · `check_devkit_profiles.py` | 前端 standalone 内核 | 非 Step1 plan 原文 |
| `验收用例-WEB-PROFILE-前端工程自治.md` | WEB-PROFILE AC | **独立轨** · step-stop `step-stop-web-admin-s1-v17.md` |

## 机械门禁（本轮复跑）

```bash
.venv/bin/pytest src/tests/integration/test_stu001_step1_stu09.py -v   # 3 passed
.venv/bin/python scripts/check_static_quality.py                      # FAIL（3 ruff）
.venv/bin/python scripts/gate_cli.py step --step 1 -k 'STU-09'     # FAIL（harness path）
```

## 结论（必填 · gate 检查）

结论：需改进

阻断理由（若有）：

1. **static quality**：3 处 import 排序（`ruff check --fix` 可修）。
2. **harness**：`web-admin/devkit/kernel/.../PATH-SNAPSHOT.md` 触发 path consistency forbidden（38 hits）。
3. **流程**：verify-1416 后增量无新 Test/step-stop · 建议 Dev 补 `step-stop` + Test 或拆 WEB-PROFILE 子 Step。

## 建议

1. Dev 修 ruff + devkit PATH-SNAPSHOT（或 exclude devkit kernel from audit scope · 需 ADR/脚本口径）。
2. 补 Test `test-*-step1-regression` 覆盖 error-registry + web-admin harness。
3. 修后复验 → `gate step --step 1 -k 'STU-09'`。
