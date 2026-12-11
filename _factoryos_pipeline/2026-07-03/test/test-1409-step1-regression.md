# Step 1 单步验收 · Test 硬性验收报告 · 阶段 1 STU-09

- **对照 plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md` · Step 1
- **命名**：`test-1409-step1-regression.md`
- **口令**：`【Test·Step 1 验收】`（对照 `step-stop-1407-step1.md`）

## 1. git diff 改动面（本 Step）

| 路径 | 变更 | plan 预期落位 | 实际落位 | 结论 |
|------|------|---------------|----------|------|
| `api/modules/studio/` | GET `/v1/studio/flows` | Step1 STU-09 | ✅ | PASS |
| `api/data/studio_wizard_steps.json` | 六步向导 JSON | Step1 | ✅ | PASS |
| `api/config/auth/middleware.py` | Studio RBAC · operator 403 | Step1 STU-09 | ✅ | PASS |
| `api/router/v1/registry.py` | 注册 studio 域（16 域） | Step1 | ✅ | PASS |
| `apps/web-admin/` | Vite+React+TS · `/studio` | Step1 | ✅ | PASS |

**未改动（符合 Step1 范围）**：integration discover/prove · path-templates — 留 Step2+。

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | pytest / 证据 | 结果 |
|-------|--------|---------------|------|
| STU-09 | operator → 403 | `test_STU09_operator_*` | **PASS** |
| STU-09 | integrator → 200 · steps≥6 | `test_STU09_integrator_*` | **PASS** |
| STU-09 | web-admin 脚手架 | `test_STU09_web_admin_*` | **PASS** |
| registry | 16 API 域含 studio | `test_api_router_domains` | **PASS**（Test 同步 15→16） |
| import_boundaries | 矩阵 | `test_import_boundaries` | **PASS** |
| 存量 | 排除 Step2–5 STU 红测 | 120 passed · 1 skipped | **PASS** |

```bash
uv run pytest src/tests/integration/test_stu001_step1_stu09.py -v   # 3 passed
uv run pytest src/tests/workflow/test_registry_harness.py::test_api_router_domains_have_usage_metadata -q
uv run pytest src/tests/ --ignore=test_stu001_step{2,3,4,5}*.py -q
# 120 passed · 1 skipped
```

## 3. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | RBAC 在 AuthMiddleware · Studio 薄路由读 JSON | ✅ |
| 写路径 | GET only · 无 Legacy 写 | ✅ |
| RBAC | operator 403 · integrator/admin 等白名单 | ✅ 对齐规格 §4 |
| 前端 | web-admin 独立 Vite 脚手架 | ✅ |
| 域注册 | studio 第 16 API 域 | ✅ |

## 4. 已改动代码测试报告（本 Step）

| 用例ID | AC/接口 | 步骤 | 结果 |
|--------|---------|------|------|
| STU-09 | GET `/v1/studio/flows` operator | 403 | **PASS** |
| STU-09 | GET `/v1/studio/flows` integrator | 200 · steps≥6 | **PASS** |
| STU-09 | web-admin scaffold | package.json · vite · studio | **PASS** |

**integrator 出参（HTTP · 摘要）**：

```json
{
  "steps": [{ "id": "connect" }, "..."],
  "actor_role": "integrator"
}
```

## 5. 架构与代码质量评估（本 Step）

| 维度 | 评估 |
|------|------|
| Studio 入口 | API 导航与 RBAC 先于 UI 业务接 API，符合 plan Step1 |
| 可扩展 | wizard JSON 与 flows 分离，Step2+ 可接 integration 域 |
| Test 维护 | `test_registry_harness` 域计数 15→16 已同步 |

## 6. 结论

**结论：通过**

- Step 1 目标 **STU-09 3/3 绿** · 存量 **120/120 绿**（Step2–5 STU 红测除外）
- 16 API 域 harness 已对齐

**下一步**：**Verify 新会话** `【Verify回合】Step 1` → `./scripts/gate step --step 1 -k 'STU-09'`
