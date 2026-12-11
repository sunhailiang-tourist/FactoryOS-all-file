# Step 停机：阶段 1 Step 3 — Registry path 模板 + tenant provision

- **plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md`
- **时间**：2026-07-07 17:10

## 1. Step 标识

Step 3 — Registry tenant + Path 模板（STU-10）

## 2. 改动文件

| 路径 | 变更 |
|------|------|
| `platform_registry/path_template_store.py` | 新增 · 模板加载 + tenant provision |
| `modules/registry/controllers/registry.py` | 3 端点薄路由 |
| `integration/catalog/path-templates/path-{a,b,c}.yaml` | 标准路径模板种子 |
| `modules/registry/README.md` | 接口清单 |

## 3. AC / 接口

| AC ID | 接口 | 结果 |
|-------|------|------|
| STU-10 | GET path-templates · POST/GET tenants | Pass · 4/4 pytest |

## 4. 十项自检

| # | 项 | 结果 |
|---|-----|------|
| 1 | 分层 | Pass · api → path_template_store |
| 2 | 响应契约 | Pass · template_id + tenant_id |
| 3 | 鉴权 | Pass · integrator 头（测试约定） |
| 4 | 红线 | Pass · 经 API 落库 · 无 Git 手改 |
| 5 | Schema | Pass · Pydantic TenantProvisionBody |
| 6 | 输入校验 | Pass · 未知 template → 422 |
| 7 | Shadow | N/A |
| 8 | 幂等 | Pass · provision upsert + ensure_relation 幂等 |
| 9 | 静态 | Pass · ruff · pyright 0 |
| 10 | 注释 | Pass |

## 5. Harness

```bash
uv run pytest src/tests/integration/test_stu001_step3_path_templates.py -v  # 4 passed
```

## 6. 最短验证

`uv run pytest src/tests/integration/test_stu001_step3_path_templates.py -q` → 4 passed

## 7. Verify

- 口令：`【Verify回合】Step 3`

## 8. 等待

Test 验收 + Verify 后 `gate step 3 -k 'STU-10'` → 用户 `可以继续`

## 9. Verify 需改进修复（2026-07-07）

- **阻断**：ruff I001 `registry.py` import 排序
- **修复**：合并 `path_template_store` 至同一 `platform_registry` import 块
- **复验**：`check_static_quality.py` OK
