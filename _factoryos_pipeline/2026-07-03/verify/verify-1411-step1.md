# Verify 回合：阶段 1 Step 1 — web-admin 脚手架 + STU-09 RBAC

> **2026-07-06 决策修正**：web-admin 工程归属 **WEB-PROFILE**（见 `corrective-frontend-autonomy-2026-07-06.md`）。本文件历史结论中「web-admin 属 STU Step1」**已废止**。


> **plan**：`plan-1356-stage1-platform-stu001.md` · **对照** `step-stop-1407-step1.md` · `test-1409-step1-regression.md`

- **step-stop**：`_factoryos_pipeline/2026-07-03/step-stop/step-stop-1407-step1.md`
- **Test 验收**：`_factoryos_pipeline/2026-07-03/test/test-1409-step1-regression.md`
- **对照 AC**：STU-09（harness `-k 'STU-09'`）

## 核对项

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | 未超 plan 1 范围 | **Pass** | studio API · RBAC · web-admin 壳；无 discover/prove/registry 写 |
| 2 | 写路径 / 红线 | **Pass** | GET only · 无 Legacy 写 · 无 os_core major 改动 |
| 3 | AC 可测 | **Pass** | STU-09 3/3 pytest 绿 |
| 4 | 分层 | **Pass** | RBAC 在 AuthMiddleware · studio 薄路由读 JSON |
| 5 | RBAC 语义 | **Pass** | operator 403 · integrator 200 · steps≥6 |
| 6 | web-admin 脚手架 | **Pass** | package.json · vite · studio 页面存在 |
| 7 | API 域注册 | **Pass** | studio 第 16 域 · registry harness |
| 8 | import_boundaries | **Pass** | 矩阵绿 |
| 9 | 静态质量 | **Fail** | ruff 7 项（含 step1 测试 import + Step2–5 红测文件） |
| 10 | 注释 | **Pass** | studio · middleware · README 中文头 |

## 范围边界

| 项 | 评估 |
|----|------|
| GET `/v1/studio/flows` 非 OpenAPI 主表 | **可接受** — plan 扩展 · README 已链 |
| Step2–5 STU 红测 ruff | **阻塞全仓 static** — 须 Dev 修或 `--fix` |
| BASE-001 存量 | **Pass** — Test 报告 120 passed |

## 机械门禁

```bash
.venv/bin/pytest src/tests/integration/test_stu001_step1_stu09.py -v   # 3 passed
.venv/bin/python scripts/check_static_quality.py                      # FAIL（7 ruff）
.venv/bin/python scripts/gate_cli.py step --step 1 -k 'STU-09'       # 待执行
```

**static quality 明细**：

- `test_stu001_step1_stu09.py` — I001 import 排序
- `test_stu001_step{2,3,4,5}_*.py` — I001/F401/E501（编码前红测，阻塞 gate）

联动链：`step-stop-1407-step1.md` → `test-1409-step1-regression.md` → 本文件

## 结论（必填 · gate 检查）

结论：需改进

阻断理由（若有）：STU-09 **行为与分层通过**，但 **static quality 未绿**，`gate step 1` 无法全绿。

## 建议

1. Dev 对 `src/tests/integration/test_stu001_step*.py` 跑 `ruff check --fix`（6 项可自动修）。
2. 修补后复验 Verify → `gate step --step 1 -k 'STU-09'`。
3. Step2 再开 integration discover/prove API。
