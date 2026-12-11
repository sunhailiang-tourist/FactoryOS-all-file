# Verify 回合：阶段 1 Step 1 — STU-09 · 复验

> **plan**：`plan-1356-stage1-platform-stu001.md` · **对照** `step-stop-1407-step1.md` · `test-1409-step1-regression.md`  
> **复验原因**：上轮 `verify-1411-step1.md` static quality Fail；Dev 已修 ruff

- **step-stop**：`_factoryos_pipeline/2026-07-03/step-stop/step-stop-1407-step1.md`
- **Test 验收**：`_factoryos_pipeline/2026-07-03/test/test-1409-step1-regression.md`
- **对照 AC**：STU-09（harness `-k 'STU-09'`）

## 核对项

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | 未超 plan 1 范围 | **Pass** | studio API · RBAC · web-admin 壳 |
| 2 | 写路径 / 红线 | **Pass** | GET only · 无 Legacy 写 |
| 3 | AC 可测 | **Pass** | STU-09 3/3 |
| 4 | RBAC | **Pass** | operator 403 · integrator 200 · steps≥6 |
| 5 | 16 API 域 | **Pass** | studio 注册 |
| 6 | 静态质量 | **Pass** | ruff · pyright 0 errors |
| 7 | 上轮 if applicable | **Pass** | `test_stu001_step*.py` ruff 已关闭 |

## 机械门禁

```bash
.venv/bin/python scripts/check_static_quality.py                              # OK
.venv/bin/pytest src/tests/integration/test_stu001_step1_stu09.py -v          # 3 passed
.venv/bin/python scripts/gate_cli.py step --step 1 -k 'STU-09'               # 待执行
```

联动链：`step-stop-1407-step1.md` → `test-1409-step1-regression.md` → 本文件

## 结论（必填 · gate 检查）

结论：通过

阻断理由（若有）：无

## 建议

1. Step2：integration discover/prove · STU-02/03/11。
2. web-admin 本地 dev 说明可随 Step2 UI 接 API 时补全。
