# Step 停机：Step 2 — CMNT-02 B1a Studio 主链 os_core

- **plan**：`_factoryos_pipeline/2026-07-08/plan/plan-0910-server-comment-debt-closure.md`
- **时间**：2026-07-08

## 1. Step 标识

Step 2 — B1a：`platform_registry` · `connector_sdk` · `rule_engine` · `graph_service`

## 2. 改动文件（27 · 零逻辑 diff）

| 模块 | 文件 |
|------|------|
| platform_registry | `__init__` · `bootstrap` · `change_request_store` · `contract_store` · `pack_store` · `session` |
| connector_sdk | `connect_test` · `mock_legacy` · `registry` · `runtime/*` |
| graph_service | `__init__` · `checksum` · `service` · `store` |
| rule_engine | `__init__` · `store` |
| 契约/测试 | `python_comment_enforced_paths.txt` · `test_cmmt_comment_gate.py` |

## 3. AC 验收

| AC ID | 结果 |
|-------|------|
| CMNT-02 B1a | ✅ 74→0 violation |
| pytest `-k CMNT-02` | ✅ 1 passed |
| 全量 pytest | ✅ 142 passed · 4 skipped |
| 注释债全量 | 621→**547**（-74） |

## 4. enforced_paths 扩容

- `connect_test.py` · `change_request_store.py` · `graph_service/service.py`

## 5. Harness（待 Test/Verify 后）

```bash
./scripts/gate step --step 2 -k 'CMNT-02'
```

## 6. 等待

Test 新会话 → Verify 新会话 → `gate step 2` 绿 → **`可以继续`**
