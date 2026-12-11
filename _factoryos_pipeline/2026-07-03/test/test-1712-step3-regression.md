# Step 3 单步验收 · Test 硬性验收报告 · 阶段 1 STU-10

- **对照 plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md` · Step 3
- **对照 step-stop**：`_factoryos_pipeline/2026-07-03/step-stop/step-stop-1710-step3.md`
- **命名**：`test-1712-step3-regression.md`（HHmm=1712）
- **口令**：`【Test·Step 3 验收】`

## 1. git diff 改动面（本 Step）

| 路径 | 变更 | plan 预期落位 | 实际落位 | 结论 |
|------|------|---------------|----------|------|
| `os_core/platform_registry/path_template_store.py` | 新增 | os_core | ✅ | PASS |
| `api/modules/registry/controllers/registry.py` | 3 端点 | api 薄路由 | ✅ | PASS |
| `integration/catalog/path-templates/path-{a,b,c}.yaml` | 种子 | catalog | ✅ | PASS |
| `api/modules/registry/README.md` | 接口清单 | README | ✅ | PASS |

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | pytest / 证据 | 结果 |
|-------|--------|---------------|------|
| STU-10 | path-a/b/c 模板列表 | `test_STU10_path_template_list_*` ×3 | **PASS** |
| STU-10 | tenant provision API | `test_STU10_tenant_provision_*` | **PASS** |
| STU-02 存量 | integration API（Step2） | step2 套件仍绿 | **PASS** |
| workflow+contract | 存量 | 50 passed · 1 skipped | **PASS** |

```bash
uv run pytest src/tests/integration/test_stu001_step3_path_templates.py -v
# 4 passed in 0.49s

uv run pytest src/tests/integration/ \
  --ignore=src/tests/integration/test_stu001_step4_studio_flow.py \
  --ignore=src/tests/integration/test_stu001_step5_package_copy.py -q
# 78 passed in 2.68s

uv run pytest src/tests/workflow/ src/tests/contract/ -q
# 50 passed, 1 skipped
```

## 3. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | `registry.py` 薄路由 → `path_template_store` | ✅ |
| 写路径 | tenant provision 经 API 落 Registry DB | ✅ |
| 红线 | 无 Git 手改租户 YAML | ✅ |
| 注释 | 文件头 + Pydantic 字段说明 | ✅ |
| 模块治理 | registry README 已更新 | ✅ |

## 4. 已改动代码测试报告（本 Step）

| 用例ID | AC/接口 | 步骤 | 结果 |
|--------|---------|------|------|
| path-a | GET `/v1/registry/path-templates` | 列表含 path-a | PASS |
| path-b | GET `/v1/registry/path-templates` | 列表含 path-b | PASS |
| path-c | GET `/v1/registry/path-templates` | 列表含 path-c | PASS |
| STU-10-provision | POST/GET `/v1/registry/tenants` | provision + 回读 tenant_id | PASS |

## 5. 架构与代码质量评估（本 Step）

- **分层**：Registry HTTP 仅编排，模板加载与 provision 逻辑集中在 `path_template_store`。
- **落位**：path 模板种子在 `integration/catalog/path-templates/`，与 plan 一致。
- **耦合**：复用 `tenant_config_store`，无重复 provision 逻辑。
- **可维护性**：标准三路 path-a/b/c 参数化测试，扩展 path-d 仅需加 YAML + 测试 id。

## 6. 结论

**结论：通过**

| 维度 | 判定 |
|------|------|
| Step3 AC（STU-10） | **通过**（4/4） |
| integration 存量（excl Step4–5 红） | **通过**（78/78） |
| workflow + contract | **通过** |

→ 可进入 **Verify 新会话**：`【Verify回合】Step 3`
