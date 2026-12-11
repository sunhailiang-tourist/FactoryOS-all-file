# Step 停机：阶段 1 Step 2 — integration API

- **plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md`
- **时间**：2026-07-07 16:38

## 1. Step 标识

Step 2 — integration 六步 API 补齐（connect/register · discover · mappings · prove）

## 2. 改动文件

| 路径 | 变更 |
|------|------|
| `src/server/api/modules/integration/controllers/integration.py` | 扩展 5 端点薄路由 |
| `src/server/os_core/connector_sdk/studio_integration.py` | 新增 Studio 业务内核 |
| `src/server/os_core/platform_registry/tenant_config_store.py` | pack_mappings · assert_pack_configured |
| `src/integration/catalog/kingdee-mock.yaml` | discover 金蝶 mock Pack |
| `src/server/api/config/dependencies/db.py` | 命名共享 SQLite 默认 URL |
| `src/tests/conftest.py` | 会话级 TEST_DATABASE_URL 共享（STU-02 计数可见） |
| `src/server/api/modules/integration/README.md` | 接口清单更新 |

## 3. AC / 接口

| AC ID | 接口 | 结果 |
|-------|------|------|
| STU-02 | POST connect/register · POST discover | Pass · 4/4 step2 pytest |
| STU-03 | POST prove/run + shadow execute | Pass |
| STU-11 | PUT mappings/{packId} secrets_ref | Pass · 明文 → 422 |

## 4. 十项自检（Pass/Fail）

| # | 项 | 结果 |
|---|-----|------|
| 1 | 分层/写路径 | Pass · api 薄路由 · 业务在 connector_sdk |
| 2 | 响应契约 | Pass · verb_candidates/verbs · IntegrationProveResult |
| 3 | 鉴权/租户 | Pass · tenant_id 请求体 + 头 |
| 4 | 红线 | Pass · integration 不写 Legacy |
| 5 | Schema | Pass · Pydantic extra=forbid |
| 6 | 输入校验 | Pass · 明文 secret 422 |
| 7 | Shadow | Pass · prove 不自动开写 · execute simulated |
| 8 | 幂等/补偿 | Pass · register studio relation_id 幂等 |
| 9 | 静态检查 | Pass · ruff |
| 10 | 注释 | Pass · 文件头/函数中文注释 |

## 5. Harness 结果

```bash
uv run pytest src/tests/integration/test_stu001_step2_integration_api.py -v
```

```text
4 passed
```

```bash
./scripts/gate step --step 2 -k 'STU-02'
```

待 Verify 新会话执行。

## 6. 最短验证路径

`uv run pytest src/tests/integration/test_stu001_step2_integration_api.py -q` → 4 passed

## 7. Verify（必填）

- 落盘：`verify/verify-<HHmm>-step2.md`
- 结论：待 Verify
- 口令：`【Verify回合】Step 2`

## 8. 等待

请 **新会话** 发送 `【Verify回合】Step 2`，通过后 `./scripts/gate step --step 2 -k 'STU-02'`，再回复 `可以继续`。

## 9. Test 需改进修复（方案 A · 2026-07-07）

- **策略**：保留会话共享 DB · K-01/K-02 对账加 `since` 时间窗
- **改动**：`test_reconciliation_w6.py` · `_reconcile_since_marker()` + `since` 传参
- **回归**：integration 存量（excl Step3–5 红）**74 passed**
