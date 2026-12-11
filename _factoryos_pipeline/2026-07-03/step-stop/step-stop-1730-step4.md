# Step 停机：阶段 1 Step 4 — Studio 六步闭环 + 开写/冻结 Audit

- **plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md`
- **时间**：2026-07-07 17:45（import 边界回修）
- **原件**：`_factoryos_pipeline/2026-07-07/step-stop/step-stop-1730-step4.md`

## 1. Step 标识

Step 4 — STU-01 六步 API 闭环 · STU-04 开写双签 Audit · STU-05 graph freeze Audit

## 2. 改动文件

| 路径 | 变更 |
|------|------|
| `connector_sdk/studio_integration.py` | mappings 纯字段映射不再强制 `secrets_ref` |
| `tenant_config_store.py` | `secrets_ref` 改为 `str \| None` |
| `tenant_service/service.py` | write_approved 真源（移除 audit_service import） |
| `api/modules/tenant/controllers/tenant.py` | STU-04 audit 编排上移 |
| `rule_engine/service.py` | `ensure_studio_ruleset_for_graph` |
| `graph_service/service.py` | 移除 rule_engine 越界 import |
| `modules/graphs/controllers/graphs.py` | freeze Studio 编排（submit + ruleset + freeze） |
| `tests/workflow/test_plan_gate_absolute.py` | CAN_VERIFY phase 归一化 |

## 3. AC / 接口

| AC ID | 行为 | 结果 |
|-------|------|------|
| STU-01 | connect→discover→mappings→graph→freeze→export 无 Git | Pass · 3/3 pytest |
| STU-04 | PUT settings `write_approved` → audit | Pass |
| STU-05 | graph freeze → audit | Pass |

## 4. 十项自检

| # | 项 | 结果 |
|---|-----|------|
| 1 | 分层 | Pass · api 编排 audit/ruleset · os_core 保持白名单 |
| 2 | 响应契约 | Pass · 既有 Graph/Integration 契约 |
| 3 | 鉴权 | Pass · integrator 头（测试约定） |
| 4 | 红线 | Pass · 无 Git 手改 · mappings 明文 secret 仍 422 |
| 5 | Schema | Pass |
| 6 | 输入校验 | Pass · STU-11 回归 4/4 |
| 7 | Shadow | N/A（沿用 Step2 prove） |
| 8 | 幂等 | Pass · freeze 已 frozen → 409（N-02 回归） |
| 9 | 静态 | Pass · ruff · pyright 0 · **import boundaries OK** |
| 10 | 注释 | Pass |

## 5. Harness

```bash
uv run python scripts/check_import_boundaries.py                    # OK
uv run pytest src/tests/integration/test_stu001_step4_studio_flow.py -v  # 3 passed
uv run pytest src/tests/integration/test_stu001_step2_integration_api.py -q  # 4 passed
uv run pytest src/tests/workflow/ src/tests/contract/ -q            # 51 passed
uv run pytest src/tests/integration/ -q --ignore=.../test_stu001_step5_package_copy.py  # 81 passed
```

## 6. 最短验证

`uv run pytest src/tests/integration/test_stu001_step4_studio_flow.py -q` → 3 passed

## 7. Verify

- 口令：`【Verify回合】Step 4`

## 8. 等待

Test **重新验收**（`test-*-step4-regression.md` 结论须「通过」）+ Verify 后 `gate step 4 -k 'STU-01'` → 用户 `可以继续`

## 9. Test 回修响应（2026-07-07）

针对 `test-1728-step4-regression.md` 阻断项：

1. **import 边界**：编排上移，未扩展 `IMPORT_BOUNDARY_REGISTRY`
   - STU-04 audit → `tenant.py` controller
   - Studio ruleset → `rule_engine.ensure_studio_ruleset_for_graph`
   - freeze 编排 → `graphs.py` controller
2. **workflow 存量**：`test_plan_gate_absolute` 增加 `CAN_VERIFY` → `PLANNING` 归一化
